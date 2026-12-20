"""Collect actual browser requests with CDP in an isolated client namespace."""

import argparse
import asyncio
import base64
import hashlib
import json
from pathlib import Path
import time

from playwright.async_api import Error, async_playwright

from lab import ENTRY, HOST, ORIGIN, PORT, SERVER, write_json
from workload import PATHS


EVENTS = {
    'Network.requestWillBeSent': 'request',
    'Network.requestServedFromCache': 'cache',
    'Network.responseReceived': 'response',
    'Network.loadingFinished': 'finish',
    'Network.loadingFailed': 'failure',
}


def validate(resources, records, protocol, timeout, final_url):
    expected = {ORIGIN + item['path']: item for item in resources}
    grouped = {url: [] for url in expected}
    unexpected = []
    for record in records.values():
        if record['url'] in grouped:
            grouped[record['url']].append(record)
        elif record['url'].startswith(('http:', 'https:')):
            unexpected.append(record)
    documents = grouped[ENTRY]
    start = documents[0].get('start') if len(documents) == 1 and documents[0]['type'] == 'Document' else None
    errors = []
    rows = []
    for url, resource in expected.items():
        matches = grouped[url]
        record = matches[0] if matches else {}
        reasons = []
        if len(matches) != 1:
            reasons.append('missing request' if not matches else 'duplicate requests')
        else:
            for field, target in [('status', resource['status']), ('protocol', protocol),
                                  ('sha256', resource['sha256']), ('body_bytes', resource['bytes'])]:
                if record.get(field) != target:
                    reasons.append(f'{field} mismatch ({record.get(field)})')
            if record.get('cache') or record.get('service_worker'):
                reasons.append('cached or service-worker response')
            for field in ('redirect', 'failure', 'body_error'):
                if record.get(field):
                    reasons.append(f'{field}: {record[field]}')
            sent, headers, finish = (record.get(field) for field in ('start', 'headers', 'finish'))
            # CDP's response event can be dispatched after the network finish timestamp.
            if None in (start, sent, headers, finish) or not (start <= sent <= finish and sent <= headers):
                reasons.append('missing or unordered CDP timestamps')
            elif finish - start > timeout:
                reasons.append('page deadline exceeded')
        rows.append(dict(resource_id=resource['id'], path=resource['path'], url=url,
                         **{key: value for key, value in record.items() if key != 'url'},
                         state='failed' if reasons else 'complete', reasons=reasons))
        if reasons:
            errors.append(resource['id'] + ': ' + ', '.join(reasons))
    if unexpected:
        errors.append('unexpected network URLs: ' + ', '.join(record['url'] for record in unexpected))
    if final_url != ENTRY:
        errors.append(f'unexpected final navigation URL: {final_url}')
    total = (1000 * (max(row['finish'] for row in rows) - start)) if not errors else None
    return dict(complete=not errors, reason=' | '.join(errors), duration_ms=total, page_start=start,
                resources=rows, unexpected=unexpected, final_url=final_url,
                connection_ids=sorted({row['connection_id'] for row in rows if row.get('connection_id') is not None}))


def result_files(directory, run_id, requested_protocol, deadline_s, outcomes):
    """Expose the operator contract alongside the retained CDP records."""
    categories = []
    with (directory / 'requests.jsonl').open('w', encoding='utf-8') as output:
        for client in outcomes:
            for record in [*client['resources'], *client.get('unexpected', [])]:
                row = {'run_id': run_id, 'client': client['client'], 'clock_id': client.get('clock_id'),
                       'request_id': record.get('request_id'), 'url': record['url'],
                       'protocol': record.get('protocol'), 'status': record.get('status'),
                       'request_ts': record.get('start'), 'headers_ts': record.get('headers'),
                       'finish_ts': record.get('finish'), 'failure_ts': record.get('failed_at'),
                       'bytes': record.get('body_bytes'), 'body_sha256': record.get('sha256'),
                       'failure_reason': ' | '.join(record.get('reasons', [])) or record.get('failure')}
                output.write(json.dumps(row, ensure_ascii=False) + '\n')
            if client['complete']:
                category = 'success'
            else:
                reason = client['reason'].lower()
                known = [('err_cert', 'certificate'), ('timeout', 'timeout'), ('deadline', 'timeout'),
                         ('protocol mismatch', 'wrong_protocol'), ('sha256 mismatch', 'content_mismatch'),
                         ('err_', 'network_or_resource'), ('status mismatch', 'network_or_resource')]
                category = next((value for marker, value in known if marker in reason), 'collector_or_resource')
            categories.append({'client': client['client'], 'outcome': category, 'failed_checks': client['reason'],
                               'page_start_ts': client.get('page_start'),
                               'page_end_ts': max(row['finish'] for row in client['resources']) if client['complete'] else None,
                               'duration_seconds': client['duration_ms'] / 1000 if client['complete'] else None,
                               'expected_resources': len(PATHS),
                               'observed_resources': sum('request_id' in row for row in client['resources']),
                               'browser': client.get('browser_version')})
    complete = all(result['complete'] for result in outcomes)
    write_json(directory / 'result.json', {'run_id': run_id, 'url': ENTRY, 'requested_protocol': requested_protocol,
               'complete': complete, 'deadline_s': deadline_s, 'clock_id': 'Chromium CDP monotonic seconds',
               'browser_settings': {'protocol_flag': protocol_flag(requested_protocol), 'cache_disabled': True,
                                    'service_workers': 'block', 'ignore_https_errors': False}, 'clients': categories})
    return complete


def protocol_flag(protocol):
    return '--disable-quic' if protocol == 'h2' else f'--origin-to-force-quic-on={HOST}:{PORT}'


async def prepare(playwright, protocol):
    browser = await playwright.chromium.launch(args=[protocol_flag(protocol), '--no-proxy-server',
        f'--host-resolver-rules=MAP {HOST} {SERVER}', '--disable-background-networking'], timeout=30000)
    try:
        context = await browser.new_context(service_workers='block', ignore_https_errors=False)
        page = await context.new_page()
        session = await context.new_cdp_session(page)
        await session.send('Network.enable', {'maxTotalBufferSize': 16_000_000,
                                               'maxResourceBufferSize': 2_000_000})
        await session.send('Network.setCacheDisabled', {'cacheDisabled': True})
    except BaseException:
        await browser.close()
        raise
    return browser, page, session


async def navigate(client, resources, protocol, timeout, screenshot=None):
    browser, page, session = client
    records = {}
    events = []
    body_tasks = []
    expected = {ORIGIN + item['path'] for item in resources}

    async def body_for(request_id, record):
        try:
            body = await session.send('Network.getResponseBody', {'requestId': request_id})
            data = base64.b64decode(body['body']) if body['base64Encoded'] else body['body'].encode('utf-8')
            record.update(body_bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
        except Error as error:
            record['body_error'] = str(error)

    def event(kind, payload):
        request_id = payload['requestId']
        timestamp = payload.get('timestamp')
        data = {'kind': kind, 'request_id': request_id, 'timestamp': timestamp}
        if kind == 'request':
            url = payload['request']['url']
            record = records.setdefault(request_id, {'request_id': request_id})
            if 'redirectResponse' in payload:
                record['redirect'] = url
                data['redirect_from_status'] = payload['redirectResponse']['status']
            record.update(url=url, start=timestamp, wall_time=payload.get('wallTime'), type=payload.get('type'),
                          initiator=payload.get('initiator', {}).get('type'))
            data.update(url=url, type=payload.get('type'), wall_time=payload.get('wallTime'),
                        initiator=record['initiator'])
        elif request_id in records:
            record = records[request_id]
            if kind == 'response':
                response = payload['response']
                details = dict(headers=timestamp, status=response['status'], protocol=response.get('protocol'),
                               connection_id=response.get('connectionId'), reused=response.get('connectionReused'),
                               cache=bool(record.get('cache') or response.get('fromDiskCache') or
                                          response.get('fromPrefetchCache')),
                               service_worker=response.get('fromServiceWorker', False))
                record.update(details)
                data.update(details)
            elif kind == 'cache':
                record['cache'] = True
            elif kind == 'finish':
                record.update(finish=timestamp, encoded_bytes=payload.get('encodedDataLength'))
                data['encoded_bytes'] = record['encoded_bytes']
                if record['url'] in expected:
                    body_tasks.append(asyncio.create_task(body_for(request_id, record)))
            elif kind == 'failure':
                record.update(failure=payload['errorText'], failed_at=timestamp)
                data['error'] = record['failure']
        events.append(data)

    for name, kind in EVENTS.items():
        session.on(name, lambda payload, kind=kind: event(kind, payload))
    release = time.monotonic_ns()
    deadline = time.monotonic() + timeout
    navigation_error = ''
    terminal = set()
    try:
        try:
            await page.goto(ENTRY, wait_until='commit', timeout=timeout * 1000)
        except Error as error:
            navigation_error = str(error)
        while not navigation_error and time.monotonic() < deadline:
            terminal = {row['url'] for row in records.values() if 'finish' in row or 'failure' in row}
            if expected <= terminal:
                break
            await asyncio.sleep(.015)
        if not navigation_error and not expected <= terminal:
            navigation_error = 'Page deadline exceeded.'
        if body_tasks:
            try:
                await asyncio.wait_for(asyncio.gather(*body_tasks), timeout=5)
            except TimeoutError:
                navigation_error += ' CDP body collection timed out.'
        result = validate(resources, records, protocol, timeout, page.url)
        if navigation_error:
            result.update(complete=False, duration_ms=None, reason=navigation_error + ' ' + result['reason'])
        if screenshot and result['complete']:
            try:
                await page.screenshot(path=screenshot, timeout=5000)
            except Error as error:
                result['screenshot_error'] = str(error)
        return {**result, 'clock_id': 'Chromium CDP monotonic seconds', 'events': events,
                'release_monotonic_ns': release, 'browser_version': browser.version}
    finally:
        await browser.close()


async def batch(args, resources):
    async with async_playwright() as playwright:
        clients = await asyncio.gather(*(prepare(playwright, args.protocol) for _ in range(args.clients)),
                                       return_exceptions=True)
        # Release all prepared clients in this event-loop turn. Startup is outside page timing.
        tasks = [navigate(client, resources, args.protocol, args.deadline,
                          args.output.parent / 'page.png' if args.screenshot and index == 0 else None)
                 for index, client in enumerate(clients) if not isinstance(client, BaseException)]
        results = iter(await asyncio.gather(*tasks, return_exceptions=True))
        outcomes = []
        for index, client in enumerate(clients, 1):
            outcome = client if isinstance(client, BaseException) else next(results)
            if isinstance(outcome, BaseException):
                outcome = dict(complete=False, duration_ms=None, reason=str(outcome), resources=[], events=[])
            outcomes.append({'client': index, **outcome})
        return outcomes


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-id', required=True)
    parser.add_argument('--url', choices=[ENTRY], required=True)
    parser.add_argument('--protocol', choices=['h2', 'h3'], required=True)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--out-dir', type=Path, required=True)
    parser.add_argument('--clients', type=int, default=1)
    parser.add_argument('--timeout-ms', type=int, default=30000)
    parser.add_argument('--screenshot', action='store_true')
    args = parser.parse_args()
    if args.timeout_ms <= 0 or args.clients <= 0:
        parser.error('--timeout-ms and --clients must be positive')
    args.deadline = args.timeout_ms / 1000
    args.out_dir.mkdir(parents=True, exist_ok=True)
    args.output = args.out_dir / 'resources.json'
    resources = json.loads(args.manifest.read_text(encoding='utf-8'))['resources']
    outcomes = asyncio.run(batch(args, resources))
    write_json(args.output, outcomes)
    raise SystemExit(0 if result_files(args.out_dir, args.run_id, args.protocol, args.deadline, outcomes) else 2)
