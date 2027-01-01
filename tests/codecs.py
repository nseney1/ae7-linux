"""Q13 synthetic comparison. In-memory test framing around Python zlib.

Original stereo integers only. No external files, audio codecs or devices.
"""
import struct
import unittest
import zlib


# Rate, retained frames, valid bits, slot order, skip, pad, attenuation.
HEADER = struct.Struct("<4sHHB2sBBB")
FRAME = struct.Struct("<hh")
RATE = 48000
MASTER = b"".join(FRAME.pack((i*331 % 65536) - 32768, 32767 - (i*179 % 65536))
                  for i in range(960))


def packet(raw, *, rate=RATE, frames=960, bits=16, slots=b"LR", skip=8, pad=3, shift=0):
    header = HEADER.pack(b"Q13a", rate, frames, bits, slots, skip, pad, shift)
    return header + zlib.compress(bytes(skip*4) + raw + bytes(pad*4), level=6)


def compare(master, stream, *, shift=0, exact=True):
    """One 20 ms test packet. Compare all retained bytes before any attenuation."""
    if len(stream) < HEADER.size or len(stream) > 8192:
        raise ValueError("packet size")
    magic, rate, frames, bits, slots, skip, pad, tag = HEADER.unpack_from(stream)
    if (magic, rate, bits, slots) != (b"Q13a", RATE, 16, b"LR") or tag > 1:
        raise ValueError("format")
    if frames != 960 or len(master) != frames * FRAME.size:
        raise ValueError("declared output length")
    if tag != shift:
        raise ValueError("level metadata")
    expected = (skip + frames + pad) * FRAME.size
    reader = zlib.decompressobj()
    try:
        decoded = reader.decompress(stream[HEADER.size:], expected + 1)
    except zlib.error:
        raise ValueError("payload") from None
    if not reader.eof or reader.unused_data or len(decoded) != expected:
        raise ValueError("payload")
    start, end = skip * FRAME.size, (skip + frames) * FRAME.size
    if any(decoded[:start]) or any(decoded[end:]):
        raise ValueError("timeline")
    pcm = decoded[start:end]
    for raw in (master, pcm):
        for i in range(0, len(raw), FRAME.size):
            if raw[i:i+4] in (b"\x72\xf8\x1f\x4e", b"\xf8\x72\x4e\x1f"):
                raise ValueError("carrier")
    if exact and master != pcm:
        raise ValueError("source mismatch")
    energy, peak, changed = [0, 0], [0, 0], 0
    for ref, got in zip(FRAME.iter_unpack(master), FRAME.iter_unpack(pcm), strict=True):
        changed += ref != got
        for i in range(2):
            energy[i] += (ref[i] - got[i])**2
            peak[i] = max(peak[i], abs(got[i] >> tag))
    return dict(error_energy=tuple(energy), peak=tuple(peak), changed_frames=changed,
                trim=(skip, pad), stored=len(stream), bps=len(stream)*8*rate//frames)


def container_page(no, flags, position, contents, serial=17):
    """Construct original single-packet Ogg pages, including the page checksum."""
    laces = bytes([255]) * (len(contents)//255) + bytes([len(contents) % 255])
    page = bytearray(struct.pack("<4sBBQIIIB", b"OggS", 0, flags, position,
                                 serial, no, 0, len(laces)) + laces + contents)
    state = 0
    for value in page:
        for bit in range(7, -1, -1):
            high = (state >> 31) ^ (value >> bit & 1)
            state = state*2 & 0xffffffff
            if high:
                state ^= 0x04c11db7
    struct.pack_into("<I", page, 22, state)
    return bytes(page)


def ogg_pages(*, gain=0, layout=0, end=1272, comment=b"", toc=0xfc):
    head = b"OpusHead" + struct.pack("<BBHIhB", 1, 2, 312, RATE, gain, layout)
    tags = b"OpusTags" + struct.pack("<II", 0, int(bool(comment)))
    if comment:
        tags += struct.pack("<I", len(comment)) + comment
    # Only the TOC and container are under test. No codec is called.
    frame = bytes([toc]) + bytes(319)
    return [container_page(0, 2, 0, head), container_page(1, 0, 0, tags),
            container_page(2, 0, 960, frame), container_page(3, 4, end, frame)]


def streaminfo(bits, frames=960, rate=48000):
    number = (rate << 44) | (1 << 41) | ((bits-1) << 36) | frames
    return b"fLaC\x80\0\0\x22" + struct.pack(">HH", 960, 960) + bytes(6) + number.to_bytes(8, "big") + bytes(16)


class Containers(unittest.TestCase):
    def test_undeclared_concealment(self):
        import codec_frames as lab
        pages = ogg_pages()
        # Keep sequence, duration and checksum consistent. The packet
        # has a configuration byte, but the actual frame is absent.
        pages[3] = container_page(3, 4, 1272, b"\xfc")
        with self.assertRaisesRegex(ValueError, "^undeclared Opus concealment$"):
            lab.ogg_info(b"".join(pages), 960)

    def test_gap(self):
        import codec_frames as lab
        pages = ogg_pages()
        with self.assertRaisesRegex(ValueError, "^Ogg page order$"):
            lab.ogg_info(b"".join(pages[:2] + pages[3:]), 960)

    def test_declared_concealment(self):
        import codec_frames as lab
        pages = ogg_pages()[:2]
        # Cross both lacing boundaries and include a final crop.
        for i, size in enumerate((254, 255, 256, 1275, 320)):
            pages.append(container_page(i+2, 4 if i == 4 else 0, (i+1)*960-648*(i == 4),
                                        b"\xfc"+bytes([i])*(size-1)))
        original = b"".join(pages)
        for slots in ((1,), (1, 2, 3), (1, 3)):
            gone, replacement = lab.loss_streams(original, 3840, slots)
            self.assertEqual(gone, b"".join(page for i, page in enumerate(pages) if i-2 not in slots))
            with self.assertRaisesRegex(ValueError, "^Ogg page order$"):
                lab.ogg_info(gone, 3840)
            expected = pages.copy()
            for slot in slots:
                expected[slot+2] = container_page(slot+2, 0, (slot+1)*960, b"\xfc")
            self.assertEqual(replacement, b"".join(expected))
            with self.assertRaisesRegex(ValueError, "^undeclared Opus concealment$"):
                lab.ogg_info(replacement, 3840)
            r = lab.ogg_info(replacement, 3840, concealed=slots)
            self.assertEqual((r["packets"], r["pre_skip"], r["pad"]), (5, 312, 648))
            self.assertEqual(r["payload"], sum(1 if i in slots else n
                                               for i, n in enumerate((254, 255, 256, 1275, 320))))
            with self.assertRaisesRegex(ValueError, "^missing Opus concealment$"):
                lab.ogg_info(original, 3840, concealed=slots)
            with self.assertRaisesRegex(ValueError, "^undeclared Opus concealment$"):
                lab.loss_streams(replacement, 3840, slots)
        for slots in ((), (0,), (-1,), (1, 1), (3, 2), (4,), (5,), (True,), (1.0,), (1, 2, 3, 4)):
            with self.subTest(slots=slots), self.assertRaisesRegex(ValueError, "^invalid loss positions$"):
                lab.loss_streams(original, 3840, slots)
        for packet in (b"\xf8", b"\xf8x"):
            altered = b"".join(pages[:3] + [container_page(3, 0, 1920, packet)] + pages[4:])
            with self.assertRaisesRegex(ValueError, "^changed Opus configuration$"):
                if len(packet) == 1:
                    lab.ogg_info(altered, 3840, concealed=(1,))
                else:
                    lab.loss_streams(altered, 3840, (1,))
        with self.assertRaisesRegex(ValueError, "^Ogg checksum$"):
            lab.loss_streams(original[:-1]+b"x", 3840, (1,))

    def test_timing(self):
        import codec_frames as lab
        pages = ogg_pages()
        raw = b"".join(pages)
        self.assertEqual(lab.ogg_info(raw, 960), dict(pre_skip=312, pad=648, packets=2,
                                                      payload=640, overhead=len(raw)-640))
        for options, msg in ((dict(gain=-1), "Opus metadata"), (dict(layout=2), "Opus metadata"),
                             (dict(end=1271), "Opus timeline"), (dict(toc=0xf8 | 1), "Opus packet"),
                             (dict(comment=b"R128_TRACK_GAIN=256"), "unreviewed tag")):
            with self.subTest(options=options):
                with self.assertRaisesRegex(ValueError, f"^{msg}$"):
                    lab.ogg_info(b"".join(ogg_pages(**options)), 960)
        for bad, msg in ((raw[:-1], "Ogg length"), (raw[:-1]+bytes([1]), "Ogg checksum"),
                         (raw+pages[0], "Ogg end"), (raw[:30], "Ogg length"),
                         (b"".join(pages[:3]), "Ogg end")):
            with self.assertRaisesRegex(ValueError, f"^{msg}$"):
                lab.ogg_info(bad, 960)

    def test_lossless_precision(self):
        import codec_frames as lab
        for bits in (16, 24, 32):
            self.assertEqual(lab.flac_info(streaminfo(bits), RATE, bits, 960),
                             dict(bits=bits, declared_frames=960, metadata_bytes=42))
        self.assertIsNone(lab.flac_info(streaminfo(16, 0), RATE, 16, 960)["declared_frames"])
        for bad, msg in ((streaminfo(24), "FLAC precision"), (streaminfo(32, 959), "FLAC duration"),
                         (streaminfo(32, rate=44100), "FLAC rate"),
                         (streaminfo(32)[:-1], "FLAC metadata")):
            with self.assertRaisesRegex(ValueError, f"^{msg}$"):
                lab.flac_info(bad, RATE, 32, 960)

    def test_packed(self):
        import codec_frames as lab
        for bits in (16, 24, 32):
            size = bits//8
            scale = 1 << (bits-1)
            vector = b"".join(x.to_bytes(size, "little", signed=True)
                              for x in (-scale, scale-1, 0, 1, 1, -1))
            exact = lab.compare_pcm(vector, vector, bits)
            self.assertEqual(exact["peak"], [scale, scale-1])
            self.assertEqual(exact["changed_frames"], 0)
            lost = vector[:-size]+bytes(size)
            with self.assertRaisesRegex(ValueError, "^sample mismatch$"):
                lab.compare_pcm(vector, lost, bits)
            result = lab.compare_pcm(vector, lost, bits, lossless=False)
            self.assertEqual(result["changed_frames"], 1)
            self.assertEqual(result["error_energy"], [0, 1])
            with self.assertRaisesRegex(ValueError, "^decoded length$"):
                lab.compare_pcm(vector, lost[:-size], bits, lossless=False)
        for order in ("72f81f4e", "f8724e1f"):
            with self.assertRaisesRegex(ValueError, "^carrier$"):
                lab.compare_pcm(MASTER, MASTER[:-4]+bytes.fromhex(order), 16, lossless=False)


class Codecs(unittest.TestCase):
    def test_first_declared_length(self):
        with self.assertRaisesRegex(ValueError, "^declared output length$"):
            compare(MASTER, packet(MASTER, frames=959))

    def test_aligned_lossless(self):
        for skip, pad in ((0, 0), (8, 3), (12, 0), (0, 13)):
            encoded = packet(MASTER, skip=skip, pad=pad)
            result = compare(MASTER, encoded)
            self.assertEqual(result["error_energy"], (0, 0))
            self.assertEqual(result["peak"], (32768, 32767))
            self.assertEqual(result["trim"], (skip, pad))
            self.assertEqual(result["stored"], len(encoded))
            self.assertEqual(result["bps"], len(encoded)*8*50)
        changed = bytearray(packet(MASTER))
        changed[:HEADER.size] = packet(MASTER, skip=9, pad=2)[:HEADER.size]
        with self.assertRaisesRegex(ValueError, "^timeline$"):
            compare(MASTER, changed)

    def test_once_only_level(self):
        # Toy attenuation tag in bits, kept separate from the dry decode.
        encoded = packet(MASTER, shift=1)
        with self.assertRaisesRegex(ValueError, "^level metadata$"):
            compare(MASTER, encoded)
        self.assertEqual(compare(MASTER, encoded, shift=1)["peak"], (16384, 16383))
        attenuated = b"".join(FRAME.pack(x//2, y//2) for x, y in struct.iter_unpack("<hh", MASTER))
        with self.assertRaisesRegex(ValueError, "^source mismatch$"):
            compare(MASTER, packet(attenuated, shift=1), shift=1)

    def test_lost_or_swapped_channel_and_one_bit(self):
        for raw in (b"".join(FRAME.pack(x, 0) for x, y in struct.iter_unpack("<hh", MASTER)),
                    b"".join(FRAME.pack(y, x) for x, y in struct.iter_unpack("<hh", MASTER)),
                    MASTER[:-2] + bytes([MASTER[-2] ^ 1, MASTER[-1]])):
            with self.assertRaisesRegex(ValueError, "^source mismatch$"):
                compare(MASTER, packet(raw))

    def test_metadata_and_payload(self):
        for params in (dict(rate=44100), dict(bits=15), dict(slots=b"RL"), dict(shift=2)):
            with self.assertRaisesRegex(ValueError, "^format$"):
                compare(MASTER, packet(MASTER, **params))
        original = packet(MASTER)
        for bad in (original[:-1], original + original, packet(MASTER[:-1]),
                    packet(bytes(100000)), original[:HEADER.size]+b"bad"):
            with self.assertRaisesRegex(ValueError, "^payload$"):
                compare(MASTER, bad)
        for marker in ("72f81f4e", "f8724e1f"):
            with self.assertRaisesRegex(ValueError, "^carrier$"):
                compare(MASTER, packet(MASTER[:-4]+bytes.fromhex(marker)))

    def test_tandem_and_concealment(self):
        # Simple precision reductions measure repeat coding error only.
        def reduce_bits(raw, step):
            return b"".join(struct.pack("<h", int(x / step)*step)
                            for x, in struct.iter_unpack("<h", raw))

        first = reduce_bits(MASTER, 8)
        direct = reduce_bits(MASTER, 10)
        tandem = reduce_bits(first, 10)
        results = [compare(MASTER, packet(raw), exact=False) for raw in (first, direct, tandem)]
        self.assertNotEqual(results[1]["error_energy"], results[2]["error_energy"])
        for raw, result in zip((first, direct, tandem), results):
            expected = [(a-b)**2 for a, b in zip(struct.unpack("<1920h", MASTER),
                                                 struct.unpack("<1920h", raw))]
            self.assertEqual(result["error_energy"], (sum(expected[::2]), sum(expected[1::2])))

        # Losing a separate 48-frame chunk cannot be an exact decode.
        lost = MASTER[:960] + MASTER[1152:]
        with self.assertRaisesRegex(ValueError, "^payload$"):
            compare(MASTER, packet(lost))
        concealed = MASTER[:960] + bytes(192) + MASTER[1152:]
        result = compare(MASTER, packet(concealed), exact=False)
        self.assertEqual(result["changed_frames"], 48)


if __name__ == "__main__":
    unittest.main()
