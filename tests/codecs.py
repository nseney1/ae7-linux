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
