"""Prepare the recorded experiment and open its interactive evidence player."""
import argparse
from pathlib import Path
import tempfile
import webbrowser
from zipfile import ZipFile

from analyze import generate
from workload import ROOT


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--no-open', action='store_true', help='prepare files without opening a browser')
    args = parser.parse_args()
    archive = ROOT / 'evidence' / 'wsl2-20261215.zip'
    output_root = ROOT / 'artifacts'
    output_root.mkdir(exist_ok=True)
    output = Path(tempfile.mkdtemp(prefix='showcase-', dir=output_root)).resolve()
    with ZipFile(archive) as bundle:
        for member in bundle.infolist():
            target = (output / member.filename).resolve()
            if target != output and output not in target.parents:
                raise ValueError(f'Unsafe archive path: {member.filename}')
        bundle.extractall(output)
    experiment = output / 'wsl2-20261215'
    generate(experiment)
    page = experiment / 'index.html'
    print(f'Player: {page}')
    if not args.no_open and not webbrowser.open(page.as_uri()):
        print('Open the player path above in a browser.')


if __name__ == '__main__':
    main()
