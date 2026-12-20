"""Disposable Linux namespaces, capture, CA, and netem for the ComNet lab."""

from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import tempfile
import time
import uuid

from workload import ROOT, SITE

HOST = 'h3.lab.test'
SERVER = '10.77.1.2'
PORT = 8443
ORIGIN = f'https://{HOST}:{PORT}'
ENTRY = ORIGIN + '/index.html'
EGRESS = 'emu-client'
CAPTURE = 'client0'


def shell(args, **kwargs):
    return subprocess.run(args, text=True, capture_output=True, timeout=kwargs.pop('timeout', 15),
                          check=kwargs.pop('check', True), **kwargs)


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + '\n', encoding='utf-8')


def stop(process, sig=signal.SIGTERM):
    if process.poll() is None:
        process.send_signal(sig)
        try:
            process.wait(timeout=8)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


class Lab:
    def __init__(self, artifact, curl):
        self.artifact = artifact
        self.curl = shutil.which(curl)
        prefix = 'comnet-' + uuid.uuid4().hex[:8]
        self.names = {role: prefix + '-' + role for role in ('client', 'emulator', 'server')}
        self.created = []
        self.server = None
        self.scratch = None

    def command(self, role, *command):
        return ['ip', 'netns', 'exec', self.names[role], *map(str, command)]

    def run(self, role, *command, **kwargs):
        return shell(self.command(role, *command), **kwargs)

    def __enter__(self):
        if os.geteuid() != 0 or not self.curl:
            raise RuntimeError('Run the isolated lab as root on Linux with a valid --curl executable')
        version = shell([self.curl, '-V']).stdout
        if not {'HTTP2', 'HTTP3'}.issubset(set(version.split())):
            raise RuntimeError('The selected curl must advertise HTTP2 and HTTP3 in curl -V')
        self.scratch = tempfile.TemporaryDirectory(prefix='comnet-private-')
        self.private = Path(self.scratch.name)
        self.env = {key: value for key, value in os.environ.items()
                    if not key.lower().endswith('_proxy') and key != 'SSLKEYLOGFILE'}
        for folder in ('home', 'data', 'config', 'site'):
            (self.private / folder).mkdir()
        self.env.update(HOME=str(self.private / 'home'), XDG_DATA_HOME=str(self.private / 'data'),
                        XDG_CONFIG_HOME=str(self.private / 'config'), COMNET_SITE=str(self.private / 'site'),
                        NO_PROXY='*')
        shutil.copytree(SITE, self.private / 'site', dirs_exist_ok=True)
        try:
            self.setup()
        except BaseException:
            self.cleanup()
            raise
        return self

    def __exit__(self, *_):
        self.cleanup()

    def setup(self):
        network = self.artifact / 'network'
        network.mkdir()
        for name in self.names.values():
            shell(['ip', 'netns', 'add', name])
            self.created.append(name)
        for role, endpoint, router, local_ip, router_ip in (
            ('client', CAPTURE, EGRESS, '10.77.0.2', '10.77.0.1'),
            ('server', 'server0', 'emu-server', SERVER, '10.77.1.1'),
        ):
            shell(['ip', 'link', 'add', endpoint, 'netns', self.names[role], 'type', 'veth',
                   'peer', 'name', router, 'netns', self.names['emulator']])
            for side, iface, address in ((role, endpoint, local_ip), ('emulator', router, router_ip)):
                self.run(side, 'ip', 'addr', 'add', address + '/24', 'dev', iface)
                self.run(side, 'ip', 'link', 'set', iface, 'up')
                self.run(side, 'ethtool', '-K', iface, 'gro', 'off', 'gso', 'off', 'tso', 'off')
            self.run(role, 'ip', 'route', 'add', 'default', 'via', router_ip)
        for role in self.names:
            self.run(role, 'ip', 'link', 'set', 'lo', 'up')
        self.run('emulator', 'sysctl', '-qw', 'net.ipv4.ip_forward=1')
        offload = {role: {iface: self.run(role, 'ethtool', '-k', iface).stdout for iface in interfaces}
                   for role, interfaces in [('client', [CAPTURE]), ('emulator', [EGRESS, 'emu-server']),
                                             ('server', ['server0'])]}
        write_json(network / 'topology.json', {'namespaces': self.names, 'direction': 'server → client',
                   'capture_interface': CAPTURE, 'impairment_interface': EGRESS, 'offload': offload,
                   'links': {role: self.run(role, 'ip', '-br', 'addr').stdout for role in self.names},
                   'routes': {role: self.run(role, 'ip', 'route').stdout for role in self.names}})
        config = self.artifact / 'Caddyfile'
        shutil.copyfile(ROOT / 'Caddyfile', config)
        result = self.run('server', 'caddy', 'validate', '--config', config, '--adapter', 'caddyfile', env=self.env)
        (network / 'caddy-validation.log').write_text(result.stdout + result.stderr, encoding='utf-8')
        with (network / 'caddy.log').open('w', encoding='utf-8') as log:
            self.server = subprocess.Popen(self.command('server', 'caddy', 'run', '--config', config,
                                                        '--adapter', 'caddyfile'), env=self.env,
                                           stdout=log, stderr=subprocess.STDOUT)
        self.ca = self.private / 'data/caddy/pki/authorities/local/root.crt'
        for _ in range(100):
            if self.server.poll() is not None:
                break
            listeners = self.run('server', 'ss', '-H', '-lntu').stdout
            if self.ca.is_file() and all(any(line.startswith(proto) and f':{PORT}' in line
                                             for line in listeners.splitlines()) for proto in ('tcp', 'udp')):
                break
            time.sleep(.1)
        else:
            raise RuntimeError('Caddy did not start with TCP and UDP listeners and a CA')
        if self.server.poll() is not None:
            raise RuntimeError('Caddy exited. Inspect network/caddy.log')
        (network / 'listeners.txt').write_text(listeners, encoding='utf-8')
        fingerprint = shell(['openssl', 'x509', '-in', self.ca, '-noout', '-fingerprint', '-sha256']).stdout
        (network / 'ca-fingerprint.txt').write_text(fingerprint, encoding='utf-8')
        shutil.copyfile(self.ca, network / 'lab-ca.crt')
        db = self.private / 'home/.pki/nssdb'
        db.mkdir(parents=True)
        self.env['COMNET_NSS_DB'] = str(db)
        shell(['certutil', '-N', '-d', f'sql:{db}', '--empty-password'])
        shell(['certutil', '-A', '-d', f'sql:{db}', '-n', 'ComNet local root', '-t', 'C,,', '-i', self.ca])
        (network / 'ca-sha256.txt').write_text(hashlib.sha256(self.ca.read_bytes()).hexdigest() + '\n')

    def cleanup(self):
        if self.server:
            stop(self.server)
        reset = {}
        for name in reversed(self.created):
            for pid in shell(['ip', 'netns', 'pids', name], check=False).stdout.split():
                try:
                    os.kill(int(pid), signal.SIGTERM)
                except ProcessLookupError:
                    pass
            result = shell(['ip', 'netns', 'del', name], check=False)
            reset[name] = {'exit': result.returncode, 'stderr': result.stderr.strip()}
        if (self.artifact / 'network').is_dir():
            write_json(self.artifact / 'network/cleanup.json', reset)
        if self.scratch:
            self.scratch.cleanup()
        if any(result['exit'] for result in reset.values()):
            raise RuntimeError('Namespace cleanup failed. Inspect network/cleanup.json')

    def qdisc(self):
        return json.loads(self.run('emulator', 'tc', '-s', '-j', 'qdisc', 'show', 'dev', EGRESS).stdout)

    @contextmanager
    def impairment(self, delay, loss, directory):
        before = self.qdisc()
        if [item['kind'] for item in before] != ['noqueue']:
            raise RuntimeError('Expected a fresh noqueue veth on the isolated egress')
        args = ['tc', 'qdisc', 'add', 'dev', EGRESS, 'root', 'netem', 'limit', '5000']
        if delay:
            args.extend(['delay', f'{delay}ms'])
        if loss:
            args.extend(['loss', 'random', f'{loss}%'])
        added = False
        evidence = {'interface': EGRESS, 'added_delay_ms': delay, 'configured_loss_percent': loss,
                    'before': before, 'command': self.command('emulator', *args) if delay or loss else []}
        try:
            if delay or loss:
                self.run('emulator', *args)
                added = True
            evidence['profile'] = self.qdisc()
            evidence['profile_text'] = self.run('emulator', 'tc', '-s', 'qdisc', 'show', 'dev', EGRESS).stdout
            if added and [item['kind'] for item in evidence['profile']] != ['netem']:
                raise RuntimeError('Netem was not applied')
            ping = self.run('client', 'ping', '-n', '-c', '3', '-i', '.15', '-W', '1', SERVER, check=False)
            (directory / 'ping.txt').write_text(ping.stdout + ping.stderr, encoding='utf-8')
            match = re.search(r'= [\d.]+/([\d.]+)/', ping.stdout)
            evidence['ping_mean_rtt_ms'] = float(match[1]) if match else None
            evidence['start'] = self.qdisc()
            yield evidence
        finally:
            try:
                evidence['end'] = self.qdisc()
                if 'start' in evidence:
                    evidence['counter_delta'] = {field: sum(q.get(field, 0) for q in evidence['end']) -
                                                       sum(q.get(field, 0) for q in evidence['start'])
                                                 for field in ('packets', 'drops', 'overlimits')}
            finally:
                if added:
                    self.run('emulator', 'tc', 'qdisc', 'del', 'dev', EGRESS, 'root')
                evidence['restored'] = self.qdisc()
                write_json(directory / 'qdisc.json', evidence)
                if [item['kind'] for item in evidence['restored']] != ['noqueue']:
                    raise RuntimeError('Netem cleanup did not restore the dedicated veth')

    @contextmanager
    def capture(self, directory):
        capture = directory / 'traffic.pcap'
        log_path = directory / 'capture.log'
        args = self.command('client', 'tcpdump', '-i', CAPTURE, '-s', '0', '-B', '8192', '-U', '--immediate-mode',
                            '-Z', 'root', '-w', capture, f'tcp port {PORT} or udp port {PORT}')
        with log_path.open('w', encoding='utf-8') as log:
            process = subprocess.Popen(args, stdout=log, stderr=subprocess.STDOUT)
            try:
                for _ in range(100):
                    if process.poll() is not None:
                        raise RuntimeError('Capture exited before the workload')
                    if 'listening on' in log_path.read_text(encoding='utf-8'):
                        break
                    time.sleep(.03)
                else:
                    raise RuntimeError('Capture readiness timed out')
                yield capture
            finally:
                # Give libpcap time to drain the last packets of a short connection.
                time.sleep(.08)
                stop(process, signal.SIGINT)
