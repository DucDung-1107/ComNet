"""Rebuild the scorecard and the offline evidence player from a run ledger."""

import argparse
from collections import defaultdict
import csv
import json
from pathlib import Path
import shutil
from statistics import median

from workload import ROOT
from lab import write_json

METRICS = {'ttfb_ms': 'curl TTFB (ms)', 'tcp_connect_ms': 'B0 TCP connect (ms)',
           'page_ms': 'Page completion (ms)', 'rtt_ms': 'ICMP RTT (ms)'}


def read(path):
    return json.loads(path.read_text(encoding='utf-8')) if path.is_file() else None


def ledger(root):
    with (root / 'ledger.csv').open(newline='', encoding='utf-8') as file:
        return list(csv.DictReader(file))


def summarize(rows, plan):
    groups = defaultdict(list)
    planned = defaultdict(int)
    for item in plan:
        if not item['warmup']:
            planned[(item['condition'], item['stack'])] += 1
    for row in rows:
        groups[(row['condition'], row['stack'])].append(row)
    summary = []
    for condition in dict.fromkeys(item['condition'] for item in plan):
        group = {'condition': condition, 'stacks': {}, 'delta': {}}
        for stack in ('B0', 'P1'):
            attempts = groups[(condition, stack)]
            valid = [row for row in attempts if row['state'] == 'complete']
            expected = planned[(condition, stack)]
            stats = {}
            for metric in METRICS:
                # The probed network RTT is recorded independently of workload success.
                eligible = attempts if metric == 'rtt_ms' else valid
                values = [(float(row[metric]), row['run_id']) for row in eligible if row.get(metric)]
                if values:
                    samples = [value for value, _ in values]
                    stats[metric] = {'median': median(samples), 'min': min(samples), 'max': max(samples),
                                     'run_ids': [run for _, run in values]}
            group['stacks'][stack] = dict(attempted=len(attempts), complete=len(valid), scheduled=expected,
                failed=[row['run_id'] for row in attempts if row['state'] != 'complete'],
                complete_clients=sum(int(row.get('page_clients_complete') or 0) for row in attempts),
                attempted_clients=sum(int(row.get('page_client_attempts') or 0) for row in attempts),
                run_ids=[row['run_id'] for row in attempts], metrics=stats,
                incomplete=len(valid) < expected)
        b0, p1 = (group['stacks'][stack]['metrics'] for stack in ('B0', 'P1'))
        group['delta'] = {metric: p1[metric]['median'] - b0[metric]['median'] for metric in b0.keys() & p1.keys()}
        summary.append(group)
    return summary


def build_player(root, manifest, rows, summary, workload):
    runs = []
    for row in rows:
        folder = root / row['artifact']
        page = read(folder / 'page/resources.json') or []
        traces = []
        for source in ('curl', 'page'):
            trace = read(folder / source / 'trace.json')
            if trace:
                packets = trace['packets']
                seen = set()
                for packet in ([trace['first_1rtt_stream']] if trace['first_1rtt_stream'] else []) + packets:
                    if packet['frame.number'] in seen:
                        continue
                    seen.add(packet['frame.number'])
                    if packet['quic.header_form'] == '0' and packet['quic.stream.stream_id']:
                        label = 'Decrypted 1-RTT STREAM'
                    elif packet['tcp.analysis.retransmission'] or packet['tcp.analysis.fast_retransmission']:
                        label = 'TCP retransmission (Wireshark analysis)'
                    elif packet['tls.handshake.type']:
                        label = 'TLS handshake message'
                    elif packet['tcp.flags.syn'] in ('True', '1'):
                        label = 'TCP SYN / SYN-ACK'
                    elif packet['quic.long.packet_type']:
                        label = 'QUIC long-header datagram'
                    else:
                        continue
                    traces.append({'label': label, 'packet': packet, 'capture': trace['source'],
                                   'capture_available': (root / trace['source']).is_file(),
                                   'export': f"{row['artifact']}/{source}/trace.json"})
                    if len(seen) >= 12:
                        break
        runs.append({**row, 'page': [{key: item[key] for key in ('client', 'page_start', 'resources', 'reason')
                                     if key in item} for item in page], 'traces': traces,
                     'curl': read(folder / 'curl/curl.json'),
                     'screenshot': f"{row['artifact']}/page/page.png" if (folder / 'page/page.png').is_file() else None})
    bundle = json.dumps({'manifest': manifest, 'runs': runs, 'scorecard': summary, 'workload': workload,
                         'metrics': METRICS}, ensure_ascii=False).replace('<', '\\u003c')
    template = (ROOT / 'player.html').read_text(encoding='utf-8')
    (root / 'index.html').write_text(template.replace('/* EXPERIMENT_DATA */null', bundle), encoding='utf-8')


def generate(root):
    rows, plan = ledger(root), read(root / 'schedule.json')
    if len({row['run_id'] for row in rows}) != len(rows):
        raise ValueError('Duplicate run IDs in attempt ledger')
    manifest = read(root / 'manifest.yaml')
    workload = read(root / 'workload/manifest.json')['resources']
    result = summarize(rows, plan)
    analysis = root / 'analysis'
    analysis.mkdir(exist_ok=True)
    write_json(analysis / 'summary.json', result)
    shutil.copyfile(Path(__file__), analysis / 'analyze.py')
    lines = [f"# Scorecard · {manifest['experiment_id']}", '',
             'Reported timings are descriptive. Brackets contain the minimum and maximum.', '',
             '| Condition | Metric | B0 median [range] | P1 median [range] | P1 − B0 | B0 complete/attempted | P1 complete/attempted |',
             '| --- | --- | ---: | ---: | ---: | ---: | ---: |']
    for group in result:
        stacks = [group['stacks'][stack] for stack in ('B0', 'P1')]
        for metric, label in METRICS.items():
            values = [stack['metrics'].get(metric) for stack in stacks]
            if not any(values):
                continue
            cells = [f"{v['median']:.2f} [{v['min']:.2f}, {v['max']:.2f}]" if v else 'Unavailable' for v in values]
            delta = group['delta'].get(metric)
            diff = f'{delta:+.2f}' if delta is not None else '—'
            counts = [f"{s['complete']}/{s['attempted']} ({s['scheduled']} scheduled)" for s in stacks]
            lines.append('| ' + ' | '.join((group['condition'], label, *cells, diff, *counts)) + ' |')
    lines.extend(('', 'Run membership, failure reasons and artifact links are in [the attempt ledger](ledger.csv), '
                  '[the summary data](analysis/summary.json) and [the evidence player](index.html).'))
    (root / 'scorecard.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    build_player(root, manifest, rows, result, workload)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('experiment', type=Path)
    args = parser.parse_args()
    generate(args.experiment.resolve())
