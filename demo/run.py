"""Run the ComNet benchmark on the disposable Linux testbed."""

import argparse
import csv
from datetime import datetime, timezone
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import random
import re
import shutil
import signal
from statistics import median
import subprocess
import sys

from lab import CAPTURE, ENTRY, HOST, PORT, SERVER, Lab, shell, write_json
from workload import MANIFEST, ROOT, verify

SEED = 20261210
CONDITIONS = [
    ('S0', 0, 0, 1, 'both'),
    *(('S1', delay, 0, 1, 'curl') for delay in (0, 50, 100)),
    *(('S2', 50, loss, 1, 'page') for loss in (0, 1, 3)),
    *(('S3', 0, 0, clients, 'page') for clients in (1, 4, 8, 16)),
]
STACKS = {'B0': ('2', 'h2', '--http2'), 'P1': ('3', 'h3', '--http3-only')}
LEDGER = ('run_id', 'condition', 'scenario', 'delay_ms', 'loss_percent', 'clients', 'pair', 'stack',
          'state', 'reason', 'rtt_ms', 'tcp_connect_ms', 'ttfb_ms', 'page_ms', 'page_clients_complete',
          'page_client_attempts', 'qdisc_drops', 'artifact')
TIMES = ('time_namelookup', 'time_connect', 'time_appconnect', 'time_pretransfer',
         'time_starttransfer', 'time_total')


def schedule(conditions, pairs):
    rng = random.Random(SEED)
    plan = []
    for scenario, delay, loss, clients, workload in conditions:
        name = f'{scenario}-d{delay}-l{loss}-c{clients}'
        for pair in range(pairs + 1):
            order = list(STACKS)
            if pair:
                rng.shuffle(order)
            for stack in order:
                run_id = f'{name}-p{pair:02d}-{stack.lower()}'
                plan.append(dict(run_id=run_id, condition=name, scenario=scenario, delay_ms=delay,
                                 loss_percent=loss, clients=clients, workload=workload, pair=pair,
                                 stack=stack, warmup=(pair == 0)))
    return plan


def observe_trace(directory, keys, stack, artifact):
    key_ready = keys.is_file() and keys.stat().st_size > 0
    args = ['tshark', '-n', '-r', directory / 'traffic.pcap', '-d', f'udp.port=={PORT},quic']
    if key_ready:
        args.extend(['-o', f'tls.keylog_file:{keys}'])
    columns = ['frame.number', 'frame.time_epoch', 'ip.src', 'ip.dst', 'tcp.srcport', 'udp.srcport',
               'tcp.flags.syn', 'tls.handshake.type', 'tls.handshake.extension.type', 'quic.header_form',
               'quic.long.packet_type', 'quic.stream.stream_id', 'tcp.analysis.retransmission',
               'tcp.analysis.fast_retransmission', 'quic.frame_type']
    result = shell([*args, '-Y', 'tcp.flags.syn == 1 || tls.handshake.type || quic.long.packet_type || '
                    'quic.stream.stream_id || tcp.analysis.retransmission || tcp.analysis.fast_retransmission',
                    '-T', 'fields', *[part for field in columns for part in ('-e', field)]], check=False, timeout=30)
    (directory / 'trace.stderr.log').write_text(result.stderr, encoding='utf-8')
    packets = []
    if result.returncode == 0:
        for row in csv.reader(result.stdout.splitlines(), delimiter='\t'):
            if len(row) == len(columns):
                packets.append(dict(zip(columns, row)))
    frames = [p for p in packets if p['quic.header_form'] == '0' and p['quic.stream.stream_id']]
    hellos = [p for p in packets if '2' in p['tls.handshake.type'].split(',') and p['ip.src'] == SERVER]
    full = (any('1' in p['tls.handshake.type'].split(',') and p['ip.src'] == '10.77.0.2' for p in packets)
            and bool(hellos) and all('41' not in p['tls.handshake.extension.type'].split(',') for p in hellos)
            and all('1' not in p['quic.long.packet_type'].split(',') for p in packets))
    trace = {'stack': stack, 'source': (directory / 'traffic.pcap').relative_to(artifact).as_posix(),
             'clock_id': 'capture epoch seconds', 'key_log_nonempty': key_ready, 'tshark_exit': result.returncode,
             'full_handshake_observed': full, 'first_1rtt_stream': frames[0] if frames else None,
             'packets': packets}
    write_json(directory / 'trace.json', trace)
    return trace


def curl_request(lab, directory, stack, deadline, expected_hash, fallback=False, trace_required=True):
    http_version, _, mode = STACKS[stack]
    if fallback:
        mode = '--http3'
    directory.mkdir()
    body = directory / 'body.html'
    keys = lab.private / (directory.parent.name + '-' + directory.name + '.keys')
    command = [lab.curl, '-q', mode, '--noproxy', '*', '--no-sessionid', '--max-time', str(deadline),
               '--cacert', lab.ca, '--resolve', f'{HOST}:{PORT}:{SERVER}', '-sS', '-o', body,
               '-w', '%{json}\n', ENTRY]
    with lab.capture(directory):
        result = lab.run('client', *command, env={**lab.env, 'SSLKEYLOGFILE': str(keys)},
                         check=False, timeout=deadline + 5)
    (directory / 'curl.stdout.json').write_text(result.stdout, encoding='utf-8')
    (directory / 'curl.stderr.log').write_text(result.stderr, encoding='utf-8')
    data = json.loads(result.stdout) if result.stdout.strip() else {}
    output_hash = sha256(body.read_bytes()).hexdigest() if body.is_file() else None
    trace = observe_trace(directory, keys, stack, lab.artifact)
    checks = {'exit': result.returncode == 0, 'http_200': data.get('response_code') == 200,
              'certificate_verified': data.get('ssl_verify_result') == 0 and result.returncode == 0,
              'body_hash': output_hash == expected_hash,
              'negotiated': data.get('http_version') == http_version,
              'new_connection': data.get('num_connects') == 1,
              'full_handshake': trace['full_handshake_observed'] if trace_required else True,
              'timings': all(isinstance(data.get(key), (int, float)) for key in TIMES)}
    record = {'complete': all(checks.values()), 'checks': checks, 'command': list(map(str, command)),
              'actual_version': data.get('http_version'), 'exit': result.returncode, 'sha256': output_hash,
              'mode': mode, 'classification': ('requested protocol' if checks['negotiated'] else
                  'fallback' if result.returncode == 0 else 'connection error'),
              'time_ms': {key: round(1000 * data[key], 3) for key in TIMES if isinstance(data.get(key), (int, float))}}
    write_json(directory / 'curl.json', record)
    if keys.is_file() and getattr(lab, 'retained_keys', None):
        target = lab.retained_keys / keys.name
        with target.open('xb') as file:
            file.write(keys.read_bytes())
        target.chmod(0o600)
    return record


def browser_request(lab, directory, stack, clients, deadline, manifest, screenshot=False):
    directory.mkdir()
    keys = lab.private / (directory.parent.name + '-browser.keys')
    command = [sys.executable, ROOT / 'collector.py', '--run-id', directory.parent.name,
               '--url', ENTRY, '--protocol', STACKS[stack][1], '--manifest', manifest, '--out-dir', directory,
               '--clients', clients, '--timeout-ms', round(deadline * 1000)]
    if screenshot:
        command.append('--screenshot')
    with lab.capture(directory):
        result = lab.run('client', *command, env={**lab.env, 'SSLKEYLOGFILE': str(keys)}, check=False,
                         timeout=deadline + 70)
    (directory / 'collector.log').write_text(result.stdout + result.stderr, encoding='utf-8')
    write_json(directory / 'collector-status.json', {'command': list(map(str, command)), 'exit': result.returncode})
    if clients == 1:
        observe_trace(directory, keys, stack, lab.artifact)
    resource_file = directory / 'resources.json'
    if result.returncode not in (0, 2) or not resource_file.is_file():
        raise RuntimeError(f'collector exit {result.returncode}. See {directory.name}/collector.log')
    outcomes = json.loads(resource_file.read_text(encoding='utf-8'))
    if len(outcomes) != clients:
        raise RuntimeError(f'collector returned {len(outcomes)} of {clients} expected clients')
    if (result.returncode == 0) != all(outcome['complete'] for outcome in outcomes):
        raise RuntimeError('Collector exit status conflicts with the saved results')
    if keys.is_file() and getattr(lab, 'retained_keys', None):
        target = lab.retained_keys / keys.name
        with target.open('xb') as file:
            file.write(keys.read_bytes())
        target.chmod(0o600)
    return outcomes


def attempt(lab, state, deadline, resources, manifest, screenshot=False, preflight=False):
    stack = state['stack']
    folder = 'preflight' if preflight else 'warmup' if state['warmup'] else stack.lower()
    directory = lab.artifact / folder / state['run_id']
    directory.mkdir(parents=True)
    row = {**state, 'state': 'failed', 'artifact': directory.relative_to(lab.artifact).as_posix(),
           'started_utc': datetime.now(timezone.utc).isoformat()}
    print(f"{state['run_id']} ({folder})", flush=True)
    reasons = []
    timed_out = False
    try:
        with lab.impairment(state['delay_ms'], state['loss_percent'], directory) as network:
            if state['workload'] in ('curl', 'both'):
                result = curl_request(lab, directory / 'curl', stack, deadline, resources[0]['sha256'])
                if result['complete']:
                    row['ttfb_ms'] = result['time_ms']['time_starttransfer']
                    if stack == 'B0':
                        row['tcp_connect_ms'] = result['time_ms']['time_connect']
                else:
                    reasons.extend(f'curl: {check}' for check, passed in result['checks'].items() if not passed)
                    timed_out = result['exit'] == 28
            if state['workload'] in ('page', 'both'):
                row['page_clients_complete'] = 0
                row['page_client_attempts'] = state['clients']
                outcomes = browser_request(lab, directory / 'page', stack, state['clients'], deadline, manifest,
                                           screenshot=screenshot)
                times = [result['duration_ms'] for result in outcomes if result['complete']]
                row['page_clients_complete'] = len(times)
                if len(times) == state['clients']:
                    row['page_ms'] = round(median(times), 3)
                else:
                    reasons.extend(f"client {result['client']}: {result['reason']}" for result in outcomes
                                   if not result['complete'])
                    timed_out |= any('deadline exceeded' in result['reason'].lower() or
                                     'timeout' in result['reason'].lower() for result in outcomes)
        row['state'] = 'timed_out' if timed_out else 'failed' if reasons else 'complete'
        row['rtt_ms'] = network['ping_mean_rtt_ms']
        row['qdisc_drops'] = network.get('counter_delta', {}).get('drops')
    except KeyboardInterrupt:
        reasons.append('interrupted')
        raise
    except (RuntimeError, ValueError, OSError, subprocess.SubprocessError) as error:
        detail = getattr(error, 'stderr', None) or str(error)
        reasons.append(detail.strip())
        if isinstance(error, subprocess.TimeoutExpired):
            row['state'] = 'timed_out'
    finally:
        row['reason'] = ' | '.join(reasons)
        row['ended_utc'] = datetime.now(timezone.utc).isoformat()
        write_json(directory / 'outcome.json', row)
        if not state['warmup']:
            with (lab.artifact / 'ledger.csv').open('a', newline='', encoding='utf-8') as file:
                csv.DictWriter(file, LEDGER, extrasaction='ignore').writerow(row)
        print(f"  {row['state']}: {row.get('ttfb_ms', '')} TTFB ms / {row.get('page_ms', '')} page ms "
              + row['reason'][:600], flush=True)
    return row


def validate_preflight(lab, deadline, resources, manifest):
    warmups = schedule([CONDITIONS[0], CONDITIONS[5]], 0)
    outcomes = [attempt(lab, item, deadline, resources, manifest, preflight=True) for item in warmups]
    trace_file = lab.artifact / 'preflight/S0-d0-l0-c1-p00-p1/curl/trace.json'
    trace = json.loads(trace_file.read_text(encoding='utf-8')) if trace_file.is_file() else {}
    decoded = bool(trace.get('key_log_nonempty') and trace.get('first_1rtt_stream'))
    passed = all(row['state'] == 'complete' for row in outcomes) and decoded
    write_json(lab.artifact / 'preflight/result.json', {'passed': passed, 'decoded_1rtt_stream': decoded,
               'runs': [row['artifact'] for row in outcomes]})
    if not passed:
        raise RuntimeError('Preflight failed. See preflight/result.json and the linked attempts')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profile', choices=('pilot', 'live', 'full'))
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--curl', default='curl')
    parser.add_argument('--scenario', choices=('S0', 'S1', 'S2', 'S3'))
    parser.add_argument('--keep-keys', type=Path, help='new private directory on a Linux filesystem, outside output')
    args = parser.parse_args()
    output = args.output.resolve()
    deadline = 30
    selections = {'full': CONDITIONS, 'pilot': [CONDITIONS[i] for i in (0, 2, 5, 10)],
                  'live': [CONDITIONS[i] for i in (0, 2, 5)]}
    conditions = selections[args.profile]
    if args.scenario:
        conditions = [condition for condition in conditions if condition[0] == args.scenario]
        if not conditions:
            parser.error('Selected scenario is unavailable in this profile')
    pairs = 5 if args.profile == 'full' else 1
    plan = schedule(conditions, pairs)
    if args.profile == 'live':
        plan = [run for run in plan if not run['warmup']]
    resources = verify()
    retained = args.keep_keys.resolve() if args.keep_keys else None
    if retained and (retained == output or output in retained.parents or retained in output.parents
                     or retained == ROOT.parent or ROOT.parent in retained.parents
                     or re.match(r'/mnt/[a-z](/|$)', str(retained))):
        parser.error('--keep-keys requires a separate private Linux directory')
    output.mkdir(parents=True)
    if retained:
        retained.mkdir(mode=0o700)
    workload = output / 'workload'
    workload.mkdir()
    manifest = workload / 'manifest.json'
    shutil.copyfile(MANIFEST, manifest)
    write_json(output / 'schedule.json', plan)
    write_json(output / 'manifest.yaml', {'schema': 1, 'experiment_id': output.name, 'profile': args.profile,
               'started_utc': datetime.now(timezone.utc).isoformat(), 'seed': SEED, 'pairs': pairs,
               'deadline_s': deadline, 'origin': ENTRY, 'workload_sha256': sha256(manifest.read_bytes()).hexdigest(),
               'capture_interface': CAPTURE, 'conditions': conditions, 'recorded_schedule': 'schedule.json',
               'metric_boundaries': {'ttfb_ms': 'curl time_starttransfer, elapsed from transfer start',
                   'tcp_connect_ms': 'B0 curl time_connect, elapsed to TCP connect', 'secure_ready_ms': None,
                   'page_ms': 'CDP navigation request to last validated loadingFinished; batch median for S3'},
               'clock_mapping': 'Capture epoch and CDP monotonic kept independent',
               'readiness': 'See validation.json and separate handoff evidence'})
    with (output / 'ledger.csv').open('w', newline='', encoding='utf-8') as file:
        csv.DictWriter(file, LEDGER).writeheader()
    tools = [('curl', [args.curl, '-V']), ('caddy', ['caddy', 'version']), ('linux', ['uname', '-srmo']),
             ('os', ['cat', '/etc/os-release']), ('cpu', ['lscpu']), ('memory', ['head', '-3', '/proc/meminfo']),
             ('tc', ['tc', '-V']), ('tcpdump', ['tcpdump', '--version']), ('tshark', ['tshark', '-v'])]
    environment = [f'{name}:\n{shell(command).stdout.strip()}' for name, command in tools]
    environment.append(f'Python: {sys.version}\nPlaywright: {version("playwright")}')
    (output / 'environment.txt').write_text('\n\n'.join(environment) + '\n', encoding='utf-8')
    outcomes = []
    with Lab(output, args.curl) as lab:
        if args.profile == 'full':
            validate_preflight(lab, deadline, resources, manifest)
        lab.retained_keys = retained
        for run in plan:
            outcomes.append(attempt(lab, run, deadline, resources, manifest, screenshot=args.profile != 'full'))
        extra = output / 'network/fallback'
        extra.mkdir()
        result = curl_request(lab, extra / 'curl', 'P1', deadline, resources[0]['sha256'], fallback=True,
                              trace_required=False)
        print(f"Fallback-capable curl check: {result['classification']} HTTP/{result['actual_version']}", flush=True)
    from analyze import generate
    generate(output)
    from validate import evaluate
    evaluate(output)
    if any(not row['warmup'] and row['state'] != 'complete' for row in outcomes):
        return 2
    return 0


if __name__ == '__main__':
    def on_term(_signum, _frame):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, on_term)
    try:
        sys.exit(main())
    except (RuntimeError, ValueError, OSError, subprocess.SubprocessError) as error:
        print(getattr(error, 'stderr', None) or str(error), file=sys.stderr)
        sys.exit(1)
