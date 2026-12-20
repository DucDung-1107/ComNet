"""Summarize recorded within-pair differences from the bundled experiment ledger."""
import csv
import io
from pathlib import Path
from statistics import median
from zipfile import ZipFile

archive = Path(__file__).parent / 'evidence' / 'wsl2-20261215.zip'
with ZipFile(archive) as bundle:
    rows = list(csv.DictReader(io.TextIOWrapper(bundle.open('wsl2-20261215/ledger.csv'), encoding='utf-8')))
for condition, metric in [('S1-d50-l0-c1', 'ttfb_ms'), ('S1-d100-l0-c1', 'ttfb_ms'),
                          ('S2-d50-l1-c1', 'page_ms'), ('S2-d50-l3-c1', 'page_ms')]:
    pairs = {}
    for row in rows:
        if row['condition'] == condition and row['state'] == 'complete' and row[metric]:
            pairs.setdefault(row['pair'], {})[row['stack']] = float(row[metric])
    differences = [v['P1'] - v['B0'] for v in pairs.values() if set(v) == {'B0', 'P1'}]
    print(f'{condition}: n={len(differences)}, median={median(differences):.2f} ms, '
          f'range=[{min(differences):.2f}, {max(differences):.2f}] ms, '
          f'HTTP/3 faster={sum(d < 0 for d in differences)}/{len(differences)}')
