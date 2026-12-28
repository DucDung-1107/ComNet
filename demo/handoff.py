"""Exercise the presentation with a fresh live run and the recorded scorecard."""

import argparse
from collections import Counter
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
import re
import time

from playwright.sync_api import expect, sync_playwright

from analyze import generate, ledger, read, summarize
from lab import write_json

SCENES = ['Reference', 'Delay', 'Loss', 'Recovery', 'Packets', 'Verdict']
REPLAY_MS = 20000  # every replay lasts about six seconds


def shown(value):
    """Round a time the way the player does, where a half always goes up."""
    return f"{Decimal(str(value)).quantize(Decimal('0.1' if abs(value) < 99.95 else '1'), ROUND_HALF_UP):,}"


def check(full, live):
    start = time.monotonic()
    rows = ledger(live)
    assert len(rows) == 6 and all(row['state'] == 'complete' for row in rows), 'Live storyboard was incomplete'
    cleanup = read(live / 'network/cleanup.json')
    assert len(cleanup) == 3 and all(item['exit'] == 0 for item in cleanup.values()), 'Live teardown failed'
    previous = read(full / 'analysis/summary.json')
    # generate() replaces the saved file, so compare first. Otherwise a second attempt would always pass.
    assert summarize(ledger(full), read(full / 'schedule.json')) == previous, 'Rebuilt scorecard differs from saved aggregates'
    generate(full)
    checks = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={'width': 1920, 'height': 1080})
        page.set_default_timeout(10000)
        problems = []
        page.on('pageerror', lambda error: problems.append(str(error)))
        page.on('request', lambda request: request.url.startswith(('file:', 'data:'))
                or problems.append(f'The offline page asked for {request.url}'))
        title, point, upper, lower, play, evidence = (
            page.locator(name) for name in ('#title', '#point', '#upper', '#lower', '#play', '#evidence'))

        def scene(name):
            page.get_by_role('navigation').get_by_role('link', name=name).click()
            expect(page.locator('nav a[aria-current=page]')).to_contain_text(name)

        def replay():
            """Play the open scene, check that this takes a while, and jump to the end."""
            expect(play).to_have_text('Play')
            play.click()
            page.wait_for_timeout(500)
            assert play.inner_text() == 'Pause', f'The replay of {title.inner_text()} ended at once'
            page.keyboard.press('End')
            expect(play).to_have_text('Play again')

        def record(name, path):
            """A link in the evidence panel leads to this file of the live run."""
            expect(evidence.get_by_role('link', name=name).first).to_have_attribute('href', path)
            assert (live / path).is_file(), f'{path} is missing'

        page.goto((live / 'index.html').as_uri())
        expect(page.locator('#recorded')).to_contain_text(read(live / 'manifest.yaml')['experiment_id'])
        play.click()
        expect(title).to_have_text('A clean link')
        expect(play).to_have_text('Pause')
        page.keyboard.press('End')
        expect(play).to_have_text('Play again')
        expect(page.locator('.row')).to_have_count(22)
        for half, protocol in ((upper, 'h2'), (lower, 'h3')):
            expect(half).to_contain_text(f'browser got {protocol}')
            expect(half).to_contain_text('11 of 11 files')
        for _ in range(20):  # a slow computer may still be decoding the images
            bars, images, fonts = page.evaluate('''[
                [...document.querySelectorAll('.row .load')].filter(bar => {
                    const box = bar.getBoundingClientRect();  // The box is there even while the bar is still covered.
                    return document.elementFromPoint(box.x + box.width / 2, box.y + box.height / 2) === bar; }).length,
                [...document.images].filter(image => image.naturalWidth).length,
                [...document.fonts].filter(font => font.status === 'loaded').length]''')
            drawn = (bars, images) == (22, 16) and fonts > 0
            if drawn:
                break
            page.wait_for_timeout(100)
        assert drawn, f'On screen: {bars} bars, {images} images, {fonts} fonts'
        checks.append('The opening led into S0, which drew 22 file bars and 16 images with both observed protocols')

        scene('Delay')
        replay()
        for half, trips in ((upper, '3 trips'), (lower, '2 trips')):
            expect(half).to_contain_text('to the first byte')
            expect(half).to_contain_text(trips)
        page.locator('#proof').click()
        expect(evidence.get_by_role('row', name='TCP connected')).to_have_text(re.compile(r'TCP connected\d+\.\d\d msno TCP'))
        expect(evidence.get_by_role('row', name='Time to first byte')).to_have_text(re.compile(r'(\d+\.\d\d ms){2}'))
        page.keyboard.press('Escape')
        expect(evidence).to_be_hidden()
        page.keyboard.press('Space')
        expect(play).to_have_text('Pause')
        checks.append('S1 showed three trips against two, the B0 TCP connection time and the TTFB of both stacks')

        scene('Loss')
        expect(title).to_have_text('50 ms of delay, 1% loss')
        for half in (upper, lower):
            expect(half).to_contain_text(re.compile(r'\d+ of [\d,]+ packets lost'))
        for before, after in (('Play', 'Pause'), ('Pause', 'Resume'), ('Resume', 'Pause')):
            expect(play).to_have_text(before)
            play.click()
            expect(play).to_have_text(after)
        expect(play).to_have_text('Play again', timeout=REPLAY_MS)
        expect(point).to_contain_text('In this pair')
        page.screenshot(path=full / 'analysis/player-desktop.png', animations='disabled')
        upper.locator('.row').first.click()
        expect(evidence).to_contain_text('Request ID')
        record('Open CDP record', 'b0/S2-d50-l1-c1-p01-b0/page/resources.json')
        checks.append('S2 played, paused and resumed, and a file row opened its CDP record')

        scene('Recovery')
        replay()
        expect(page.locator('#recorded')).to_contain_text('separate pilot')
        expect(upper.locator('.figure')).to_have_text('2 images')
        expect(lower.locator('.figure')).to_have_text('0 images')
        page.locator('#proof').click()
        record('Captures and decoded traces', 'hol-case/captures-and-traces.zip')
        record('Pilot method and limits', 'hol-case/README.md')
        page.keyboard.press('Escape')
        scene('Packets')
        replay()
        expect(upper).to_contain_text('0 streams')
        page.locator('.packet.page').first.click()
        expect(page.locator('#choices')).to_contain_text(re.compile(r'goes to the server .* it reads: stream 0, the request'))
        page.keyboard.press('e')
        expect(evidence.get_by_role('row').filter(has_text='Decrypted 1-RTT STREAM').first).to_be_visible()
        record('Open capture', 'p1/S0-d0-l0-c1-p01-p1/curl/traffic.pcap')
        page.keyboard.press('Escape')
        checks.append('The loss pilot and a decrypted P1 stream led to their retained captures')

        page.set_viewport_size({'width': 420, 'height': 900})
        for name in SCENES:
            scene(name)
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), f'{name} is too wide for a phone'
        page.set_viewport_size({'width': 1920, 'height': 1080})
        page.goto((full / 'index.html').as_uri())
        visited = []
        for _ in range(30):
            page.keyboard.press('PageDown')
            page.wait_for_timeout(100)
            name = page.locator('nav a[aria-current=page]').inner_text(timeout=2000).split(' ', 1)[1]
            if name not in visited:
                visited.append(name)
        assert visited == SCENES, f'A presenter remote walked through {visited}'
        checks.append('A presenter remote walked through all six scenes, which also fit a 420 px screen')

        for group in previous:
            metric = 'ttfb_ms' if group['condition'].startswith('S1') else 'page_ms'
            for stack, name in (('B0', 'HTTP/2'), ('P1', 'HTTP/3')):
                stat = group['stacks'][stack]['metrics'].get(metric)
                if not stat:
                    continue  # every run of this setting failed
                text = f"{name}: median {shown(stat['median'])} ms, from {shown(stat['min'])} to {shown(stat['max'])} ms"
                column = f".score[data-settings='{group['condition']}']"
                assert page.locator(f'{column} button[aria-label$="{text}"]').count(), f"{group['condition']}: {text} is not shown"
        done = Counter((row['condition'], row['pair']) for row in ledger(full) if row['state'] == 'complete')
        pairs = [pair for pair, runs in done.items() if runs == 2]
        expect(page.locator('.duel')).to_have_count(len(pairs))
        page.locator('.score button').first.click()
        expect(evidence.locator('a[href$="outcome.json"]')).to_have_count(previous[0]['stacks']['B0']['attempted'])
        page.keyboard.press('Escape')
        page.locator('.duel[data-settings^=S0]').first.click()
        expect(title).to_have_text('A clean link')
        expect(page.locator('.row')).to_have_count(22)
        assert not problems, problems
        checks.append(f'The verdict showed the saved medians and ranges, their runs and one bar for each of {len(pairs)} complete pairs')
        browser.close()
    return {'status': 'PASS', 'live_id': live.name, 'full_id': full.name, 'live_attempts': len(rows),
            'replay_check_elapsed_s': round(time.monotonic() - start, 3), 'checks': checks,
            'command': f'python demo/handoff.py {full.name} {live.name}'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('full', type=Path)
    parser.add_argument('live', type=Path)
    args = parser.parse_args()
    full, live = args.full.resolve(), args.live.resolve()
    saved = full / 'analysis/handoff.json'
    # A check that stops halfway must not leave an older PASS behind.
    write_json(saved, {'status': 'FAIL', 'live_id': live.name, 'full_id': full.name})
    result = check(full, live)
    write_json(saved, result)
    print('\n'.join(result['checks']))
