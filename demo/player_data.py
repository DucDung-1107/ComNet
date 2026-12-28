"""Read the recorded material that only the evidence player needs: the two-sided loss pilot and the page assets."""

from base64 import b64encode
import csv
import io
import struct
from zipfile import ZipFile

from lab import SERVER
from workload import IMAGE_PATHS, ROOT, SITE

FONTS = ROOT / 'fonts'
PILOT = ROOT / 'evidence/hol-prototype-20261220'
COLUMNS = ('frame', 'time', 'source', 'seq', 'length', 'udp_length', 'packet', 'streams', 'offsets',
           'stream_lengths', 'h2_streams', 'h2_path', 'h3_path')


def data_url(path, kind):
    return f'data:{kind};base64,{b64encode(path.read_bytes()).decode()}'


def font_faces():
    """Embed the fonts, so the player looks the same on every computer without a network."""
    return '\n'.join(f'@font-face {{ font-family: Montserrat; font-weight: {path.stem.split("-")[1]}; '
                     f'src: url({data_url(path, "font/woff")}) format("woff"); }}'
                     for path in sorted(FONTS.glob('montserrat-*.woff')))


def page_images():
    """The eight images exactly as the lab serves them, keyed by request path."""
    return {path: data_url(SITE / path[1:], 'image/png') for path in IMAGE_PATHS}


def wire(path):
    """List what a capture shows to someone without the session keys: time, direction and size of each packet."""
    raw = path.read_bytes()
    if raw[:4] != b'\xd4\xc3\xb2\xa1' or raw[20:24] != b'\x01\0\0\0':
        return None  # not a complete tcpdump file with microsecond times and Ethernet frames
    server, packets, at = bytes(map(int, SERVER.split('.'))), [], 24
    while at + 16 <= len(raw):
        seconds, micros, kept = struct.unpack_from('<3I', raw, at)
        ip, at = raw[at + 16 + 14:at + 16 + kept], at + 16 + kept
        if at > len(raw):
            break  # the file ends in the middle of this packet
        ip_header, total = (ip[0] & 15) * 4, struct.unpack_from('!H', ip, 2)[0]
        segment = ip[ip_header:]
        packets.append({'ms': seconds * 1000 + micros / 1000, 'server': ip[12:16] == server,
                        'bytes': total - ip_header - (8 if ip[9] == 17 else (segment[12] >> 4) * 4)})
    return [{**packet, 'ms': round(packet['ms'] - packets[0]['ms'], 3)} for packet in packets]


def numbers(text):
    return [int(value) for value in text.split(',') if value]


def arrange(lane):
    """Label every piece of one ordered lane: the TCP byte stream, or a single QUIC stream.

    A lane hands over its bytes in order, so a piece is readable once every earlier piece has arrived.
    A piece that starts below the highest offset already sent repeats something that was lost.
    """
    arrival = {}
    for piece in lane:
        if piece['arrived'] is not None:
            arrival[piece['at']] = min(arrival.get(piece['at'], piece['arrived']), piece['arrived'])
    starts, highest = sorted({piece['at'] for piece in lane}), -1
    for piece in lane:
        repeated, highest = piece['at'] < highest, max(highest, piece['at'])
        if piece['arrived'] is None:
            piece.update(role='lost', readable=None)
            continue
        earlier = [arrival.get(start) for start in starts if start <= piece['at']]
        readable = None if None in earlier else max(earlier)
        waits = readable is None or readable > piece['arrived']
        piece.update(role='repair' if repeated else 'waits' if waits else 'in order', readable=readable)


def pilot():
    """Follow recorded losses of both protocols through the captures on both sides of the emulator.

    Both captures ran on one machine and share its clock. Every time is in milliseconds after the first lost packet
    of a stretch left the server. `arrived` is None when the client-side capture never saw the packet.
    """
    archive, window, delay = PILOT / 'captures-and-traces.zip', 115, 50
    if not archive.is_file():
        return None
    with ZipFile(archive) as bundle:
        def decoded(name):
            reader = csv.reader(io.StringIO(bundle.read(name).decode('utf-8')), delimiter='\t')
            return [dict(zip(COLUMNS, row + [''] * len(COLUMNS))) for row in reader]

        h2_server, h2_client = decoded('h2/server-decoded.tsv'), decoded('h2/client-decoded.tsv')
        h3_server, h3_client = decoded('h3/server-decoded.tsv'), decoded('h3/client-decoded.tsv')

    def since(lost, row):
        return round((float(row['time']) - float(lost['time'])) * 1000, 3)

    def segments(rows):
        return [row for row in rows if row['source'] == SERVER and int(row['length'] or 0)]

    # Wireshark names a stream at the segment that completes one of its HTTP/2 frames. The bytes that follow in the
    # same segment, and the segments without a name, belong to the frame that is completed next.
    streams, following = {}, []
    for row in reversed(segments(h2_server)):
        named = numbers(row['h2_streams'])
        streams[row['seq']] = list(dict.fromkeys(named + following))
        following = named[:1] or following

    def gap(frame):
        """Every TCP segment that was due within the window after this lost one."""
        lost = next(row for row in h2_server if row['frame'] == frame)
        queue = []
        for row in segments(h2_server):
            if not 0 <= since(lost, row) <= window - delay:
                continue
            # The emulator holds each packet for 50 ms, which tells a first arrival from a later repeat.
            match = next((item for item in segments(h2_client) if item['seq'] == row['seq']
                          and delay <= since(row, item) <= delay + 30), None)
            queue.append({'at': int(row['seq']), 'bytes': int(row['length']), 'streams': streams[row['seq']],
                          'sent': since(lost, row), 'arrived': since(lost, match) if match else None,
                          'server_frame': int(row['frame']), 'client_frame': int(match['frame']) if match else None})
        arrange(queue)
        return queue

    h2_files = {numbers(row['h2_streams'])[-1]: row['h2_path'] for row in h2_server if row['h2_path']}

    # HTTP/3: the client never sees server packet 29. Server packet 55 repeats its stream and offset.
    lost = next(row for row in h3_server if row['source'] == SERVER and row['packet'] == '29')
    received = {}
    for row in h3_client:
        if row['source'] == SERVER:
            for number in numbers(row['packet']):
                received.setdefault(number, row)
    h3_files = {numbers(row['streams'])[-1]: row['h3_path'] for row in h3_server if row['h3_path']}
    shown, others = [12, 16, 20, 24], []
    lanes, packets = {}, []
    for row in h3_server:
        if row['source'] != SERVER or not row['streams']:
            continue
        number, offsets = numbers(row['packet'])[0], iter(numbers(row['offsets']))
        match, pieces = received.get(number), []
        arrived, sizes = since(lost, match) if match else None, numbers(row['stream_lengths'])
        for stream in numbers(row['streams']):
            # The first frame of a stream starts at offset 0 and carries no offset field.
            pieces.append({'stream': stream, 'at': next(offsets) if stream in lanes else 0, 'arrived': arrived})
            lanes.setdefault(stream, []).append(pieces[-1])
            # Every frame but the last one of a packet states its size.
            if stream not in shown and h3_files.get(stream) in IMAGE_PATHS and arrived and 0 < arrived <= window:
                others.append({'path': h3_files[stream], 'bytes': sizes[len(pieces) - 1], 'arrived': arrived})
        packets.append({'number': number, 'sent': since(lost, row), 'arrived': arrived,
                        'server_frame': int(row['frame']), 'client_frame': int(match['frame']) if match else None,
                        'pieces': pieces})
    for lane in lanes.values():
        arrange(lane)
    for packet in packets:
        packet['pieces'] = [piece for piece in packet['pieces'] if piece['stream'] in shown]
    return {'id': PILOT.name, 'recorded': '2026-12-20', 'delay_ms': delay, 'loss_percent': 3, 'window_ms': window,
            # The client never sees server frames 395 and 397. Frames 416 and 418 repeat their sequence numbers.
            # The report describes another loss of the same run, server frame 699.
            'h2': {'packets': gap('395'), 'report': gap('699'),
                   'files': {stream: path for stream, path in h2_files.items() if path in IMAGE_PATHS}},
            # The later HTTP/3 packets show how the losses inside the window end.
            'h3': {'packets': [packet for packet in packets if packet['pieces'] and -9 <= packet['sent'] <= 160],
                   'files': {stream: h3_files[stream] for stream in shown}, 'others': others}}
