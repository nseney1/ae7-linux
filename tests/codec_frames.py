"""Inspect the specific generated Q13 fixtures, without a decoder or file I/O.

FLAC metadata is only a cross-check. An external decode and the original
samples are required for any comparison. The Opus profile is one fixed
20 ms packet per page with no continued packets or gain metadata.
"""
import struct

LIMIT = 8*1024*1024
RATES = (44100, 48000, 88200, 96000)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def tags(data):
    # Only bounded, unpadded vendor and encoder identifiers in this trial.
    require(8 <= len(data) <= 1024, "unreviewed tag")
    n = int.from_bytes(data[:4], "little")
    require(n <= 128 and n+8 <= len(data), "unreviewed tag")
    count = int.from_bytes(data[n+4:n+8], "little")
    tail = data[n+8:]
    if not count:
        require(not tail, "unreviewed tag")
        return
    require(count == 1 and len(tail) >= 4 and int.from_bytes(tail[:4], "little") == len(tail)-4
            and tail[4:].lower().startswith(b"encoder="), "unreviewed tag")


def flac_info(data, rate, bits, frames):
    """Cross-check the metadata prefix, including the unknown-length streaming case."""
    require(len(data) <= LIMIT and data[:4] == b"fLaC", "FLAC metadata")
    require(rate in RATES and 0 < frames <= 10*rate, "FLAC request")
    start = 4
    for index in range(4):
        require(start+4 <= len(data), "FLAC metadata")
        header = data[start]
        kind = header & 127
        length = int.from_bytes(data[start+1:start+4], "big")
        start += 4
        require(start+length <= len(data) and length <= 65536, "FLAC metadata")
        block = data[start:start+length]
        start += length
        if index == 0:
            require(kind == 0 and length == 34, "FLAC metadata")
            smallest, largest = struct.unpack_from(">HH", block)
            require(16 <= smallest <= largest, "FLAC block")
            descriptor = int.from_bytes(block[10:18], "big")
            require(descriptor >> 44 == rate, "FLAC rate")
            require((descriptor >> 41) & 7 == 1, "FLAC layout")
            require(bits in (16, 24, 32) and ((descriptor >> 36) & 31)+1 == bits, "FLAC precision")
            total = descriptor & ((1 << 36)-1)
            require(total in (0, frames), "FLAC duration")
        elif kind == 4:
            tags(block)
        else:
            require(kind == 1 and not any(block), "FLAC metadata")
        if header & 128:
            return dict(bits=bits, declared_frames=total or None, metadata_bytes=start)
    raise ValueError("FLAC metadata")


def page_checksum(page):
    value = 0
    for i, octet in enumerate(page):
        if not 22 <= i < 26:
            value ^= octet << 24
        for _ in range(8):
            value = ((value << 1) & 0xffffffff) ^ (0x04c11db7 if value & 0x80000000 else 0)
    return value


def ogg_info(data, frames, *, concealed=()):
    """Verify container timing only for the fixed 48 kHz stereo experiment."""
    return _opus_pages(data, frames, concealed)[0]


def _positions(slots):
    require(type(slots) is tuple and 1 <= len(slots) <= 3
            and all(type(i) is int and 1 <= i < 501 for i in slots)
            and tuple(sorted(set(slots))) == slots, "invalid loss positions")


def _opus_pages(data, frames, concealed):
    if concealed != ():
        _positions(concealed)
    require(0 < frames <= 480000 and len(data) <= LIMIT, "Ogg length")
    at = count = payload = 0
    serial = None
    ended = False
    pages = []
    while at < len(data):
        require(not ended, "Ogg end")
        require(count < 504 and len(data)-at >= 27, "Ogg length")
        magic, version, flags, pos, stream, index, check, n = struct.unpack_from("<4sBBQIIIB", data, at)
        require(magic == b"OggS" and not version, "Ogg header")
        require(index == count and serial in (None, stream), "Ogg page order")
        serial = stream
        require(n > 0 and at+27+n <= len(data), "Ogg length")
        packet_at = at+27+n
        parts = data[at+27:packet_at]
        require(parts[-1] < 255 and all(x == 255 for x in parts[:-1]), "Ogg lacing")
        end = packet_at + sum(parts)
        require(end <= len(data), "Ogg length")
        require(check == page_checksum(data[at:end]), "Ogg checksum")
        packet = data[packet_at:end]
        if count == 0:
            require(flags == 2 and pos == 0 and len(packet) == 19 and
                    packet[:10] == b"OpusHead\x01\x02", "Opus header")
            skip, rate, gain, layout = struct.unpack_from("<HIhB", packet, 10)
            require(rate == 48000 and not gain and not layout, "Opus metadata")
        elif count == 1:
            require(not flags and not pos and packet[:8] == b"OpusTags", "Opus tags")
            tags(packet[8:])
        else:
            require(flags in (0, 4), "Ogg flags")
            require(1 <= len(packet) <= 1275 and packet[0] & 3 == 0, "Opus packet")
            config = packet[0] >> 3
            require(config in (1, 5, 9, 13, 15, 19, 23, 27, 31), "Opus duration")
            if count-2 in concealed:
                require(not flags, "invalid loss positions")
                require(len(packet) == 1, "missing Opus concealment")
                require(packet[0] == pages[-1][2], "changed Opus configuration")
            else:
                require(len(packet) > 1, "undeclared Opus concealment")
            pages.append((at, end, packet[0]))
            payload += len(packet)
            expected = (count-1)*960
            ended = flags == 4
            if ended:
                pad = expected-pos
                require(0 <= pad < 960 and pos == skip+frames, "Opus timeline")
            else:
                require(pos == expected, "Opus timeline")
        at = end
        count += 1
    require(ended, "Ogg end")
    require(not concealed or concealed[-1] < len(pages)-1, "invalid loss positions")
    info = dict(pre_skip=skip, pad=pad, packets=count-2, payload=payload, overhead=len(data)-payload)
    return info, pages


def loss_streams(data, frames, slots):
    """Remove pages or explicitly request concealment on known generated packets."""
    _positions(slots)
    _, pages = _opus_pages(data, frames, ())
    require(slots[-1] < len(pages)-1, "invalid loss positions")
    dropped, requested = bytearray(), bytearray()
    start = 0
    for i in slots:
        at, end, toc = pages[i]
        require(toc == pages[i-1][2], "changed Opus configuration")
        dropped.extend(data[start:at])
        requested.extend(data[start:at])
        # Keep header, stream, position and sequence. One lacing value
        # describes the TOC alone, with zero bytes of coded audio.
        page = bytearray(data[at:at+26])
        page.extend((1, 1, toc))
        struct.pack_into("<I", page, 22, page_checksum(page))
        requested.extend(page)
        start = end
    dropped.extend(data[start:])
    requested.extend(data[start:])
    return bytes(dropped), bytes(requested)


def compare_pcm(source, decoded, bits, *, lossless=True):
    """Packed signed stereo in the original frame order, without gain or a delay search."""
    require(bits in (16, 24, 32), "precision")
    size = bits//8
    require(0 < len(source) <= 960000*size*2 and len(source) == len(decoded)
            and len(source) % (2*size) == 0, "decoded length")
    for data in (source, decoded):
        for i in range(0, len(data)-3, 4):
            require(data[i:i+4] not in (b"\x72\xf8\x1f\x4e", b"\xf8\x72\x4e\x1f"), "carrier")
    if lossless:
        require(decoded == source, "sample mismatch")
    changed = 0
    peak, error = [0, 0], [0, 0]
    for frame in range(0, len(source), 2*size):
        changed += source[frame:frame+2*size] != decoded[frame:frame+2*size]
        for channel in (0, 1):
            i = frame + size*channel
            ref = int.from_bytes(source[i:i+size], "little", signed=True)
            got = int.from_bytes(decoded[i:i+size], "little", signed=True)
            peak[channel] = max(peak[channel], abs(got))
            error[channel] += (ref-got)**2
    return dict(peak=peak, error_energy=error, changed_frames=changed)
