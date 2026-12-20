"""Evaluate the seven acceptance gates using fixtures and testbed evidence."""

import argparse
from copy import deepcopy
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory, mkdtemp

from analyze import ledger, read, summarize
from lab import ENTRY, EGRESS, ORIGIN, write_json
from workload import PATHS, ROOT, SITE, verify


def fixtures():
    from collector import validate

    resources = verify()
    with TemporaryDirectory() as temp:
        changed = Path(temp) / 'site'
        shutil.copytree(SITE, changed)
        css = changed / 'assets/site.css'
        css.write_bytes(css.read_bytes() + b' ')
        try:
            verify(changed)
        except ValueError:
            pass
        else:
            raise AssertionError('The workload verifier accepted a mutated CSS')

    records = {}
    for index, resource in enumerate(resources):
        url = ORIGIN + resource['path']
        records[str(index)] = dict(url=url, type='Document' if index == 0 else 'Other', start=1,
                                  headers=1.01, finish=1.02, status=200, protocol='h3',
                                  body_bytes=resource['bytes'], sha256=resource['sha256'])
    assert validate(resources, records, 'h3', 30, ENTRY)['complete']
    for field, value in [('cache', True), ('protocol', 'h2'), ('sha256', 'bad'), ('failure', 'timeout'),
                         ('finish', 32), ('start', None), ('headers', None), ('status', 404)]:
        changed = deepcopy(records)
        changed['1'][field] = value
        assert not validate(resources, changed, 'h3', 30, ENTRY)['complete'], field
    changed = deepcopy(records)
    del changed['1']
    assert not validate(resources, changed, 'h3', 30, ENTRY)['complete'], 'missing resource'
    changed['duplicate'] = changed['2']
    assert 'duplicate' in validate(resources, changed, 'h3', 30, ENTRY)['reason']

    rows = [{'run_id': str(i), 'stack': stack, 'condition': 'fixture', 'state': state, 'ttfb_ms': metric}
            for i, (stack, state, metric) in enumerate([('B0', 'complete', '9'), ('B0', 'complete', '3'),
                ('B0', 'failed', '1000'), ('P1', 'complete', '2'), ('P1', 'complete', '6')])]
    plan = [{**row, 'warmup': False} for row in rows]
    result = summarize(rows, plan)[0]
    b0, p1 = result['stacks']['B0'], result['stacks']['P1']
    assert (b0['complete'], b0['attempted'], p1['complete'], p1['attempted']) == (2, 3, 2, 2)
    assert b0['metrics']['ttfb_ms'] == {'median': 6, 'min': 3, 'max': 9, 'run_ids': ['0', '1']}
    assert p1['metrics']['ttfb_ms']['run_ids'] == ['3', '4'] and result['delta']['ttfb_ms'] == -2


def evaluate(root):
    fixture_error = ''
    try:
        fixtures()
    except (ValueError, AssertionError, OSError) as error:
        fixture_error = str(error) or type(error).__name__
    rows = ledger(root)
    plan = read(root / 'schedule.json') or []
    topology = read(root / 'network/topology.json') or {}
    cleanup = read(root / 'network/cleanup.json') or {}
    by_stack = lambda stack, scene: [row for row in rows if row['stack'] == stack and row['scenario'] == scene]

    def artifact(row, path):
        return read(root / row['artifact'] / path)

    listeners = (root / 'network/listeners.txt').read_text(encoding='utf-8')
    both_listeners = all(re.search(rf'(?m)^{proto}\s+.*:8443\s', listeners) for proto in ('tcp', 'udp'))
    qdiscs = [artifact(row, 'qdisc.json') for row in rows]
    paired_loss = all(any(row['scenario'] == 'S2' and stack == row['stack'] and q and
                          float(row['loss_percent']) > 0 and 'loss' in q['profile_text']
                          for row, q in zip(rows, qdiscs)) for stack in ('B0', 'P1'))
    net = (set(topology.get('namespaces', {})) == {'server', 'emulator', 'client'}
           and topology.get('impairment_interface') == EGRESS and both_listeners and len(cleanup) == 3
           and all(result['exit'] == 0 for result in cleanup.values()) and paired_loss
           and all(q and [item['kind'] for item in q['restored']] == ['noqueue'] for q in qdiscs))
    curl_checks = [artifact(row, 'curl/curl.json') for stack in ('B0', 'P1') for row in by_stack(stack, 'S0')]
    fallback = read(root / 'network/fallback/curl/curl.json')
    protocol = (len(curl_checks) >= 2 and all(check and check['complete'] for check in curl_checks)
                and {check['actual_version'] for check in curl_checks if check} == {'2', '3'}
                and len({check['sha256'] for check in curl_checks if check}) == 1 and fallback is not None
                and fallback['classification'] in ('requested protocol', 'fallback', 'connection error'))
    collector = all(any((page := artifact(row, 'page/resources.json')) and len(page[0]['resources']) == 11
                        and page[0]['complete'] for row in by_stack(stack, 'S0')) for stack in ('B0', 'P1'))
    trace = any((capture := artifact(row, 'curl/trace.json')) and capture['key_log_nonempty']
                and capture['first_1rtt_stream'] and (root / capture['source']).is_file()
                and (curl := artifact(row, 'curl/curl.json')) and curl['actual_version'] == '3'
                and curl['complete'] for row in by_stack('P1', 'S0'))
    matches = {row['run_id'] for row in rows} == {row['run_id'] for row in plan if not row['warmup']}
    previous = read(root / 'network/interruption-check.json')
    handoff = read(root / 'analysis/handoff.json')
    workload = read(root / 'workload/manifest.json')
    workload_ok = (workload == read(ROOT / 'workload.json') and len(workload['resources']) == len(PATHS))
    gates = []

    def report(gate, outcome, path, detail, complete=True):
        gates.append({'gate': gate, 'status': 'INCOMPLETE' if not complete else 'PASS' if outcome else 'FAIL',
                      'command': 'python demo/validate.py <experiment>', 'artifact': path,
                      'software_versions': 'environment.txt', 'reason': detail})

    report('workload', workload_ok and not fixture_error, 'workload/manifest.json',
           fixture_error or '11 frozen resources checked and a mutated copy rejected')
    report('network', net and previous and previous.get('restored') is True, 'network/',
           'Listeners, isolated veth, paired nonzero profile and teardown checked. '
           'SIGTERM cleanup is verified by the separate interruption drill.' if previous else
           'Interruption drill or paired impairment evidence is pending.', complete=bool(previous and paired_loss))
    report('protocol', protocol, 'ledger.csv', 'Strict HTTP/2 and HTTP/3, TLS and body checks plus --http3 classification',
           complete=len(curl_checks) >= 2)
    report('collector', collector and not fixture_error, 'ledger.csv',
           fixture_error or 'Browser outcomes and CDP integrity, timing, cache and protocol rejection fixtures',
           complete=bool(by_stack('B0', 'S0') and by_stack('P1', 'S0')))
    report('trace', trace, 'ledger.csv', 'Verified HTTP/3 and a matched capture with a decrypted 1-RTT STREAM frame',
           complete=bool(by_stack('P1', 'S0')))
    report('analysis', matches and not fixture_error and (root / 'analysis/summary.json').is_file(),
           'analysis/summary.json', fixture_error or 'Schedule membership and statistic fixture checked')
    report('handoff', handoff and handoff.get('status') == 'PASS', 'analysis/handoff.json',
           'Independent live run, cleanup and browser evidence replay check' if handoff else
           'A separate replay and handoff check is still required.', complete=bool(handoff))
    write_json(root / 'validation.json', gates)
    for gate in gates:
        print(f"{gate['status']:10} {gate['gate']}: {gate['reason']}")
    return gates


def interruption_check(root, curl):
    root = root.resolve()
    output = Path(mkdtemp(prefix='interruption-check-', dir=root / 'network'))
    command = [sys.executable, Path(__file__).resolve(), str(output), '--hold-netem', curl]
    process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        ready = subprocess.run(['timeout', '20', 'sh', '-c', 'while [ ! -f "$1" ]; do sleep .1; done',
                                'wait-netem', str(output / 'ready')], check=False)
        if ready.returncode == 0:
            process.send_signal(15)
        stdout, stderr = process.communicate(timeout=20)
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()
    qdisc = read(output / 'qdisc.json') or {}
    cleanup = read(output / 'network/cleanup.json') or {}
    restored = (process.returncode == 130 and [q['kind'] for q in qdisc.get('profile', [])] == ['netem']
                and [q['kind'] for q in qdisc.get('restored', [])] == ['noqueue'] and len(cleanup) == 3
                and all(item['exit'] == 0 for item in cleanup.values()))
    evidence = [(output / name).relative_to(root).as_posix() for name in ('qdisc.json', 'network/cleanup.json')]
    write_json(root / 'network/interruption-check.json', {'restored': restored, 'command': list(map(str, command)),
               'exit': process.returncode, 'stderr': stderr, 'stdout': stdout, 'evidence': evidence})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('experiment', nargs='?', type=Path)
    parser.add_argument('--fixtures-only', action='store_true')
    parser.add_argument('--check-interrupt', metavar='CURL')
    parser.add_argument('--hold-netem', metavar='CURL', help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.fixtures_only:
        fixtures()
        print('PASS workload, collector and analysis fixtures')
    elif args.hold_netem:
        import signal
        import time
        from lab import Lab

        def interrupt(*_):
            raise KeyboardInterrupt

        signal.signal(signal.SIGTERM, interrupt)
        try:
            with Lab(args.experiment, args.hold_netem) as lab:
                with lab.impairment(50, 1, args.experiment):
                    (args.experiment / 'ready').touch()
                    time.sleep(30)
        except KeyboardInterrupt:
            sys.exit(130)
    elif args.experiment:
        if args.check_interrupt:
            interruption_check(args.experiment, args.check_interrupt)
        evaluate(args.experiment)
    else:
        parser.error('An experiment directory or --fixtures-only is required')
