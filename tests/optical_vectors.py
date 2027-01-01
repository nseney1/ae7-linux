"""IEC 61937 silence vectors. No codec or command dependency in make test.

Running this module directly regenerates only silence in pipes. FFmpeg
provides the encoder and IEC multiplexer. GStreamer's a52dec (liba52)
decodes the independent AC-3 payload to memory. No audio sinks or devices.
"""
import hashlib
import os
import struct
import subprocess
import tempfile
import zlib


def unpack(data, sha):
    burst = zlib.decompress(bytes.fromhex(data))
    if len(burst) != 6144 or hashlib.sha256(burst).hexdigest() != sha:
        raise ValueError("corrupt silence fixture")
    return burst


STEREO = unpack(
    "78daedd1314bc34018c6f1378b1d5c3238b8b4829f2314456751c7e2e692124245100fcc10dcd3b95b3fc18d"
    "b9b16b06299dbce5b852c9902d52d2a101117304915611b296e7b7bdf7de1f2ee47e7d7461111d3eee5f5f9e"
    "1cbc9dadf6ee6ec3d07eb6ed9bd332c88af12ce816e52ceb8e7fa6f2bd78dd3cf96b4a8b87cfff6fd4d3cbfa"
    "eae3fc98422246be5a8a24cd878b9cb6e8f65c33c757c124961e973d1ef7bc50366f46d26c5a24a281723a39"
    "cb7f5796d6492aa24c79d3ba89a5cb9b377d6ebe894831e1a7cb6152558bcdaa4d5a3b73c526be0ceac6bcd2"
    "548d9b91d9452d253a03e654d5d60badaa4a75942831cdbe1b1e93dbbc09fb66b75b7fcae54f2b0200000000"
    "0000000000d8315f86805678",
    "0e68d2edc4f3a47b31937eb80bdaf8215b8f6a45300bd9423d389d21e3dde1c4")

SURROUND = unpack(
    "78daed94bf8b13411cc5bf21124e24086223e1360a57f80f5c22774b889d959d4d0aeb83302e589829164c6b"
    "915b2cbd2b72bd049bcba4d810c42253c55cb5cd901f3098c089b91bb6f0160ee34e92613d62e1167a20f3e9"
    "267cf7e5cdfb3ee6e545f66902e051e5d6bd8745e3e26ba1f86ebef169e3f18d07cfee179e07f6d4aff7edc2"
    "f7e0f4d20ffad3425dfdf227a7b9e8ecc4995f9e3ebfae7f88332f4fd9fa7b3faebba97f4983d3b8ee44b033"
    "fff1e5cdddad3b6f9fc0164006d88420c49c96695456e00a170e45997ecb3b68344be5a6576e782538069864"
    "1063a4850cc7dd7517b45d812927b5292bf7bc929a8612809f96ba8c3874d77057e0361735ca486faa54e517"
    "0069403e230451b6e90c56984381bb1cb1891f79683401524002a9cb9143079bcbd9e1009b5cb0573e6a4e94"
    "6ad38306c0790ab2109204664b3f82503edb9f2d389b9986c08807a4e4476eaa1e809d94ff40101715aa5231"
    "1c6c1261b34610b92986de3b89e53d650e6ad6a9486546023b7213a6524c00ea485dccb8509950572a236677"
    "220fa1f72380dc48eab691c02e57d30e350df6a2833c3b4ae5284c6508e3242c38b4a49f21c1e640a82c2937"
    "1c648e48b910b939097764013a947ecce10ccf56c8dde70c8b6dd723377b619279203de9c7b0b0a966c54c2a"
    "b35cdd6a6cffb2a33d805e5eea5a2c5eab2aa69a9669b25a0b1df4a3548e3dd957fbe3f29ed7d0afee7abf82"
    "94d4452c5eabf6a94ad038c3a62b08f2836833612ad524dcc65095f7bc867ee1f57e8d80e5a40fdc8ed32a81"
    "d52c1f38346f1054185dd9cc0940c2827379cf7fdfaf8cf3bb7ea9f7304eabaebe875d4ebeadbf87e334fc35"
    "c63741a3d168341a8d46a3d168341a8de63fe527ae7bf687",
    "4013579af6030c9ad6dc9ce9e3a3cb7465ecd45a6a2f3fd641119a61212fe456")

HIGH_RATE = unpack(
    "78daed943f4ac4401487df226821582bb8d1232c9666090bf6dec12bd8bc29025e40b21710e2318459162ba7"
    "cc09c63fa418b0986c48b301411366876d26c5fab091f77529c2c797fc666ed767d72380091e5ee0ecf4e3ea"
    "71ffe6e9f23b5d366d6192bc4d4d931769b2cb93329f5fbf7fbb3027f9c3ddec1c4858b0b6ace76a1ad54295"
    "36b341f2aa373e1b9a0b0f10a3b9983a1f0ee00a2709104114b82d1bb2b96f09ef14d31e48a9a42f8b231964"
    "295d191cd3bae2ce2616be4c96619b917dd9aaa5b9f4486b55fa323dd64192b7beecbea0fe313d7ed57e1db5"
    "d003b8fdc39ab87b5b5b5f96a9f0ea2bebce1bbcd05c479d2daa7c9915615b6b3765b4d577bbeff7eeca5085"
    "575f605f5636e433b6c3890662998c17725b2607707724ace08fd019300cc3300cc3300cc3300cc330ff921f"
    "56eed22d",
    "db85b4e47c02665f7505e4698dcc7449681de1941d00f19aeee934afd161d366")


def verify(layout, rate, expected, channels):
    # Some encoder builds flush a second silent frame.
    command = ["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error",
               "-f", "lavfi", "-i", "anullsrc=r=48000:cl=" + layout, "-frames:a", "1",
               "-c:a", "ac3", "-b:a", rate, "-f", "spdif", "pipe:1"]
    stream = subprocess.check_output(command, timeout=10)
    if stream[:6144] != expected:
        raise ValueError(f"encoder output differs for {layout} {rate}")
    header = struct.unpack_from("<4H", expected)
    bits = int(rate[:-1]) * 32
    if header != (0xf872, 0x4e1f, 1, bits) or any(expected[8 + bits // 8:]):
        raise ValueError("unexpected preamble, length or padding")
    payload = bytearray(expected[8:8 + bits // 8])
    payload[::2], payload[1::2] = payload[1::2], payload[::2]
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, GST_REGISTRY=tmp + "/registry.bin", XDG_CACHE_HOME=tmp)
        pipeline = ["gst-launch-1.0", "-q", "fdsrc", "fd=0", "!", "ac3parse", "!",
                    "a52dec", "!", "fdsink", "fd=1", "sync=false"]
        raw = subprocess.check_output(pipeline, env=env, input=payload * 3, timeout=15)
    frames = 3 * 1536
    samples = struct.unpack(f"<{channels * frames}f", raw)
    if not all(abs(value) < 0.00001 for value in samples):
        raise ValueError("unexpected decoded signal")
    print(f"{layout} {rate} {hashlib.sha256(expected).hexdigest()} "
          f"liba52 {frames} x {channels} peak {max(map(abs, samples)):.3g}")


if __name__ == "__main__":
    verify("stereo", "192k", STEREO, 2)
    verify("5.1", "448k", SURROUND, 6)
    verify("stereo", "384k", HIGH_RATE, 2)
