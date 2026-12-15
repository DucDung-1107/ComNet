"""Generate and verify the exact, deterministic HTTP lab workload."""

import argparse
import hashlib
import json
from pathlib import Path
import struct
import zlib

ROOT = Path(__file__).resolve().parent
SITE = ROOT / 'site'
MANIFEST = ROOT / 'workload.json'
IMAGE_PATHS = [f'/assets/image-{number:02d}.png' for number in range(1, 9)]
PATHS = ['/index.html', '/assets/site.css', '/assets/site.js', *IMAGE_PATHS]


def chunk(kind, data):
    return struct.pack('!I', len(data)) + kind + data + struct.pack('!I', zlib.crc32(kind + data))


def terrain(seed):
    width, height = 224, 144
    pixels = bytearray()
    for y in range(height):
        pixels.append(0)
        for x in range(width):
            ridge = ((x - 3 * y + 23 * seed) ** 2 + (2 * x + y) ** 2) // 96
            texture = ((x * 1103515245 ^ y * 2654435761 ^ seed * 2246822519) >> 13) & 15
            tone = abs((ridge + x + 4 * seed) % 112 - 56)
            contour = 24 if ridge % 13 < 2 else 0
            pixels.extend((22 + tone + seed * 9 + contour, 53 + tone * 2 + texture,
                           60 + tone + (9 - seed) * 8 + contour))
    header = struct.pack('!IIBBBBB', width, height, 8, 2, 0, 0, 0)
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', header)
            + chunk(b'IDAT', zlib.compress(pixels, level=0)) + chunk(b'IEND', b''))


def snapshot(site):
    paths = sorted('/' + path.relative_to(site).as_posix() for path in site.rglob('*') if path.is_file())
    if paths != sorted(PATHS):
        raise ValueError(f'Expected exactly the 11 declared files, found {paths}')
    resources = []
    for index, path in enumerate(PATHS, 1):
        body = (site / path[1:]).read_bytes()
        resources.append(dict(id=f'R{index:02d}', path=path, status=200, bytes=len(body),
                              sha256=hashlib.sha256(body).hexdigest()))
    return {'schema': 1, 'encoding': 'identity', 'resources': resources}


def verify(site=SITE, manifest=MANIFEST):
    expected = json.loads(manifest.read_text(encoding='utf-8'))
    actual = snapshot(site)
    if expected != actual:
        raise ValueError('Workload bytes or hashes do not match the frozen manifest')
    return actual['resources']


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['generate', 'verify'])
    args = parser.parse_args()
    if args.action == 'generate':
        for number, path in enumerate(IMAGE_PATHS, 1):
            (SITE / path[1:]).write_bytes(terrain(number))
        MANIFEST.write_text(json.dumps(snapshot(SITE), indent=2) + '\n', encoding='utf-8')
    print(f'Verified {len(verify())} resources')
