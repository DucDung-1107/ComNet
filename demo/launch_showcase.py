"""Prepare the recorded experiment and open its interactive evidence player."""
import argparse
import shutil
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
    pilot = ROOT / 'evidence' / 'hol-prototype-20261220'
    if (pilot / 'README.md').is_file() and (pilot / 'captures-and-traces.zip').is_file():
        destination = experiment / 'hol-case'
        destination.mkdir()
        for name in ('README.md', 'captures-and-traces.zip'):
            shutil.copy2(pilot / name, destination / name)
        section = """<section class="card" id="hol-pilot">
          <div class="eyebrow">Separate recorded pilot - HTTP/2 and HTTP/3 - 3% configured loss</div>
          <h2>Trace recovery across two protocol runs</h2>
          <p class="muted">The HTTP/2 and HTTP/3 runs below are separate recorded executions with independent loss events.</p>
          <h3>HTTP/2 - shared TCP byte stream</h3>
          <div class="pilot-flow">
            <div><strong>1 - Server capture</strong>Frame 699 carries TCP sequence 621538, 1448 bytes.</div>
            <div><strong>2 - Client sees later bytes</strong>Frame 687 carries sequence 622986 while the preceding range is absent.</div>
            <div><strong>3 - Missing range arrives</strong>Frame 697 carries sequence 621538, 50.691 ms after the later range.</div>
            <div><strong>4 - Request context</strong>Wireshark reassembly identifies HTTP/2 streams 11, 13 and 15 for images 03, 04 and 05.</div>
          </div>
          <p class="muted">HTTP/2 decoded fields may represent data reassembled across TCP segments; the timestamps show arrival ordering at the client capture.</p>
          <h3>HTTP/3 - independently ordered QUIC streams</h3>
          <p>Two captures flank the network emulator. Decoded server request headers associate stream 12 with image-01 and stream 24 with image-04.</p>
          <div class="pilot-flow">
            <div><strong>1 - Sent</strong>Server packet 29 carries stream 12 at offset 9650.</div>
            <div><strong>2 - Gap observed</strong>Packet 29 is absent from the client capture.</div>
            <div><strong>3 - Another stream arrives</strong>Client packet 31 carries stream 24 before the later stream 12 observation.</div>
            <div><strong>4 - Same offset received</strong>Client packet 55 carries stream 12 at offset 9650.</div>
          </div>
          <p class="muted">Capture observations describe packet and stream events. Application-delivery timing and exact byte equality require additional instrumentation.</p>
          <div class="links"><a href="hol-case/README.md">Pilot method and limits</a><a href="hol-case/captures-and-traces.zip">Download captures and decoded traces</a></div>
        </section>"""
        page.write_text(page.read_text(encoding='utf-8').replace('<!-- HOL_PILOT_SECTION -->', section), encoding='utf-8')
    print(f'Player: {page}')
    if not args.no_open and not webbrowser.open(page.as_uri()):
        print('Open the player path above in a browser.')


if __name__ == '__main__':
    main()
