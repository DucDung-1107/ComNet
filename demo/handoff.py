"""Exercise the presentation with a fresh live run and the recorded scorecard."""

import argparse
from pathlib import Path
import time

from playwright.sync_api import expect, sync_playwright

from analyze import generate, ledger, read
from lab import write_json


def check(full, live):
    start = time.monotonic()
    rows = ledger(live)
    assert len(rows) == 6 and all(row['state'] == 'complete' for row in rows), 'Live storyboard was incomplete'
    cleanup = read(live / 'network/cleanup.json')
    assert len(cleanup) == 3 and all(item['exit'] == 0 for item in cleanup.values()), 'Live teardown failed'
    previous = read(full / 'analysis/summary.json')
    assert generate(full) == previous, 'Rebuilt scorecard differs from saved aggregates'
    checks = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={'width': 1440, 'height': 1080})
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.goto((live / 'index.html').as_uri())
        expect(page.locator('.comparison article')).to_have_count(2)
        expect(page.locator('.waterfall-row')).to_have_count(22)
        expect(page.locator('.comparison')).to_contain_text('observed h2')
        expect(page.locator('.comparison')).to_contain_text('observed h3')
        checks.append('S0 verified both observed page stacks and 22 waterfall rows')
        event = page.locator('#events option').filter(has_text='P1 · Decrypted 1-RTT STREAM').first
        page.locator('#events').select_option(value=event.get_attribute('value'))
        expect(page.locator('#packet')).to_contain_text('Stream ID(s)')
        expect(page.get_by_role('link', name='Open capture')).to_have_attribute('href', 'p1/S0-d0-l0-c1-p01-p1/curl/traffic.pcap')
        href = page.get_by_role('link', name='Open capture').get_attribute('href')
        assert (live / href).is_file(), 'Player capture link is missing'
        checks.append('S0 opened a real decoded P1 event and located its pcap')
        page.locator('#scene').select_option('S1-d50-l0-c1')
        expect(page.locator('.comparison')).to_contain_text('TCP connect')
        expect(page.locator('.comparison article').nth(1)).not_to_contain_text('TTFB Unavailable')
        checks.append('S1 showed B0 TCP connection timing and TTFB for both stacks')
        page.locator('#scene').select_option('S2-d50-l1-c1')
        expect(page.locator('#condition')).to_contain_text('1% configured loss')
        page.get_by_role('button', name='Play waterfall').click()
        page.get_by_role('button', name='Pause waterfall').click()
        page.get_by_role('button', name='Resume waterfall').click()
        page.locator('.waterfall-row button').first.click()
        expect(page.locator('#resource')).to_contain_text('Request ID')
        expect(page.get_by_role('link', name='Open CDP record')).to_have_attribute('href', 'b0/S2-d50-l1-c1-p01-b0/page/resources.json')
        expect(page.get_by_role('button', name='Play waterfall')).to_be_visible(timeout=6000)
        page.screenshot(path=full / 'analysis/player-desktop.png', animations='disabled')
        page.set_viewport_size({'width': 420, 'height': 900})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'Mobile view has page-level overflow'
        checks.append('S2 played and paused the waterfall, inspected a CDP record and verified responsive layout')
        page.goto((full / 'index.html').as_uri())
        page.locator('#score button').first.click()
        expect(page.locator('#membership a').first).to_be_visible()
        assert not errors, errors
        checks.append('Regenerated full scorecard matched saved aggregates and exposed run membership')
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
    result = check(full, live)
    write_json(full / 'analysis/handoff.json', result)
    print('\n'.join(result['checks']))
