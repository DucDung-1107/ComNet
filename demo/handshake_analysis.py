"""Summarize client-observed handshake-flight intervals in archived decoded traces."""
from decimal import Decimal
from pathlib import Path
from statistics import median
from zipfile import ZipFile
import json

archive = Path(__file__).parent / 'evidence' / 'wsl2-20261215.zip'
with ZipFile(archive) as bundle:
    for delay in (0, 50, 100):
        for stack in ('b0', 'p1'):
            times = []
            for pair in range(1, 6):
                name = f'wsl2-20261215/{stack}/S1-d{delay}-l0-c1-p{pair:02}-{stack}/curl/trace.json'
                trace = json.loads(bundle.read(name))
                packets = trace['packets']
                start = next(p for p in packets if p['ip.src'] == '10.77.0.2' and
                    (p['tcp.flags.syn'] == 'True' if stack == 'b0' else '0' in p['quic.long.packet_type'].split(',')))
                end = next(p for p in packets if p['ip.src'] == '10.77.0.2' and '20' in p['tls.handshake.type'].split(','))
                times.append((Decimal(end['frame.time_epoch']) - Decimal(start['frame.time_epoch'])) * 1000)
            print(f'{delay}ms {stack}: n={len(times)}, median={median(times):.3f} ms, range=[{min(times):.3f}, {max(times):.3f}]')
