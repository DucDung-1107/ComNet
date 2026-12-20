"""Summarize curl-reported secure handshake completion from recorded artifacts."""
import json
from pathlib import Path
from statistics import median
from zipfile import ZipFile

archive = Path(__file__).parent / 'evidence' / 'wsl2-20261215.zip'
with ZipFile(archive) as bundle:
    for delay in (0, 50, 100):
        for stack in ('b0', 'p1'):
            samples = []
            for pair in range(1, 6):
                name = (f'wsl2-20261215/{stack}/S1-d{delay}-l0-c1-'
                        f'p{pair:02}-{stack}/curl/curl.json')
                result = json.loads(bundle.read(name))
                if not result['complete']:
                    raise ValueError(f'Incomplete: {name}')
                samples.append(result['time_ms']['time_appconnect'])
            print(f'{delay} ms {stack}: n={len(samples)}, median={median(samples):.3f}, '
                  f'range=[{min(samples):.3f}, {max(samples):.3f}] ms')
