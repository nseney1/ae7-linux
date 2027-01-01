# Synthetic codec measurements

## Scope and sources

On 2027-01-01 UTC a separate process encoded and decoded **only original generated signals**. No audio codec was added to the CLI, build, packages or required test environment. The [fixture checks](../../../tests/codec_frames.py) inspect only the generated metadata and compare decoded integers. They implement neither general file validation nor an audio codec. The [earlier packet tests](../../../tests/codecs.py) still exercise zlib and a private test header separately.

* Read [RFC 9639](https://www.rfc-editor.org/rfc/rfc9639.html), December 2024, for FLAC. Checked the [verified corrections](https://www.rfc-editor.org/rfc/inline-errata/rfc9639.html) 8256 (sample labelling in §8.2) and 8810 (left shift for precision padding in §9.2.2). Use signed little-endian **packed** 24-bit words only at the external comparison boundary. AE7's raw 24-bit input continues to use sign extension in a 32-bit word. Do not pass these packed bytes directly to AE7.
* Checked [RFC 6716](https://www.rfc-editor.org/rfc/rfc6716.html), September 2012, its [2017 update](https://www.rfc-editor.org/rfc/rfc8251.html) and [RFC 7845](https://www.rfc-editor.org/rfc/rfc7845.html), April 2016. The [verified correction 4853](https://www.rfc-editor.org/rfc/inline-errata/rfc6716.html) concerns the range encoder. The experiment makes no claim about an implementation of that equation. [RFC 3533](https://www.rfc-editor.org/rfc/rfc3533.html), May 2003, is informational. The [Ogg corrections](https://www.rfc-editor.org/rfc/inline-errata/rfc3533.html) 6796 and 8825 clarify segments and the checksum over the complete page with the check field zeroed. The inline renderings were used to identify corrections only. The direct errata service and separate inline listings for RFC 7845 and 8251 were unavailable. No assertion of exhaustive corrections or conformance.
* Checked [IETF Trust provisions](https://trustee.ietf.org/documents/trust-legal-provisions/) and [FFmpeg licensing](https://ffmpeg.org/legal.html) on the same date. No specification code, example vectors, library or codec binary are copied into the project. Existing FFmpeg 6.1.1-3ubuntu5 reports GPL v2 or later. The main installed libopus0 1.4-1build1 notice lists BSD-3-Clause. These identify the local comparison tools only. No distribution or patent conclusion. Original work remains MIT with the separate kernel terms intact.

## Digital results

The [follow-up with stored files](seek.md) compares five seek positions, two Opus decoders, whole-page removal and three patterns of explicit missing-frame requests. All earlier source and encoded hashes were matched. Preserve the precision failures below even when a suffix matches the full decode.

The first 4801-frame probe at 48 kHz round-tripped 16- and 24-bit integers. Its 32-bit result had 24 valid bits. A second probe removed one 20 ms Opus page. The external decode returned 47041 instead of 48001 frames. The first new local gap test found no container checker. The [expanded tests](../../../tests/codecs.py) now reject page loss, altered data, wrong timing, nonzero gain, unexpected tags, incompatible layouts, a changed final word, truncation and wrong FLAC precision. Run `python3 -B tests/codecs.py -v` without any external decoder.

The measured inputs were one second plus one frame of two different sweeps with known excursions and a small final pair. No normalization, fitting, level compensation or alignment search. Compare every decoded frame in order. A single differing bit or changed width fails lossless acceptance. For lossy coding the result is descriptive only. The 100 ms output trim reproduced the exact corresponding suffix in every complete case. That is a decoded trim check. Random-access seeking in a stored asset was not tested.

### FLAC

| Hz | Source bits | Declared bits | Source bytes | Stored bytes | Changed stereo frames |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 44100 | 16 | 16 | 176404 | 75391 | 0 |
| 48000 | 16 | 16 | 192004 | 72516 | 0 |
| 88200 | 16 | 16 | 352804 | 116684 | 0 |
| 96000 | 16 | 16 | 384004 | 118452 | 0 |
| 44100 | 24 | 24 | 264606 | 156410 | 0 |
| 48000 | 24 | 24 | 288006 | 162237 | 0 |
| 88200 | 24 | 24 | 529206 | 277654 | 0 |
| 96000 | 24 | 24 | 576006 | 294567 | 0 |
| 44100 | 32 | 24 | 352808 | 157077 | 44101 |
| 48000 | 32 | 24 | 384008 | 161575 | 48001 |
| 88200 | 32 | 24 | 705608 | 281031 | 88201 |
| 96000 | 32 | 24 | 768008 | 291492 | 96000 |

All 16- and 24-bit results matched. **All four 32-bit cases failed** even though the output size matched after decoding. The selected external encoder wrote 24 valid bits. This concerns these settings and implementation. It does not establish a FLAC format limit. The pipe output did not specify total frames in STREAMINFO. The comparison required the generated length independently. No artwork, user tags, seek table or archival feature was qualified.

### Ogg Opus

At 48000 Hz using 16-bit stereo, mapping family 0 and zero gain, each result had 51 packets in separate audio pages, 960 frames each, with 312 frames skipped at the beginning and 647 removed from the end. Both the initial and tandem decodes were checked against the **original**. The last three columns are FL / FR. Squared error sums are integer counts squared, not a measure of listener preference. Storage rate includes headers and page overhead for this short file.

| Target kbit/s | Payload bytes | Other bytes | Total bytes | Stored bit/s | First absolute sample peaks | First squared error sums | Tandem squared error sums |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 64 | 8160 | 1549 | 9709 | 77670.38 | 32768 / 25386 | 211211138217 / 65122060428 | 381364897767 / 134632533754 |
| 96 | 12240 | 1549 | 13789 | 110309.7 | 24339 / 26998 | 82921718861 / 36818577370 | 150416315617 / 76288858179 |
| 128 | 16320 | 1600 | 17920 | 143357.01 | 29742 / 30247 | 43176933404 / 18041990329 | 83847777804 / 33178922770 |
| 192 | 24480 | 1600 | 26080 | 208635.65 | 26599 / 28147 | 23235250957 / 7386031573 | 44407725226 / 13262600910 |

The second coding pass increased squared error on both channels in all four cases. The first 64 kbit/s decode reached the negative rail in FL. Endpoint contact is digital evidence only. Removing one complete data page at index 23 left 47041 decoded frames in every case. Page-order validation rejected each damaged stream. No missing audio was reconstructed or scored as a match. Loss concealment, FEC, DRED, enhancement, speech intelligibility, intersample peaks and listening quality remain untested here.

## Local process measurements

These are external process costs for the 48000 Hz S16 case. Compare two FFmpeg PCM copies with encode and decode, alternating order over two warm-up and 30 measured pairs. First verify the source, encoded and decoded bytes. Report combined user and system CPU, elapsed monotonic time, nearest-rank p95 and maximum elapsed time in ms. Peak KiB gives the largest single-process maximum resident set reported by the utility. Δ is the median paired CPU change and the 10th to 21st ordered changes. Startup, piping, metadata and packing are included. The external tools can have their own CPU dispatch. These are not Blood timings, real-time limits or reasons to add a dependency.

| Codec or target | CPU | Elapsed | p95 | Max | Peak KiB | Δ CPU |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| FLAC | 86.66 / 91.163 | 88.169 / 93.228 | 93.338 / 100.269 | 94.949 / 101.444 | 46284 / 53820 | +4.281 (+3.364 to +5.840) |
| 64 | 87.242 / 96.797 | 88.66 / 98.117 | 98.884 / 106.87 | 102.407 / 109.958 | 46296 / 47244 | +9.741 (+8.140 to +11.336) |
| 96 | 85.185 / 96.542 | 86.695 / 97.419 | 92.086 / 106.302 | 108.968 / 109.12 | 46296 / 47180 | +11.502 (+10.263 to +13.964) |
| 128 | 89.326 / 101.742 | 90.603 / 102.475 | 107.964 / 112.725 | 114.035 / 118.396 | 46372 / 47228 | +11.646 (+10.053 to +12.568) |
| 192 | 87.111 / 101.009 | 88.443 / 101.95 | 96.259 / 107.046 | 104.376 / 108.822 | 46304 / 47212 | +12.789 (+12.001 to +15.026) |

Linux 7.0.0-56-generic, i9-9900K, 16 logical CPUs, powersave policy, 04:34:00–04:34:37 UTC, load 5.97 to 5.98. Local raw `build/codec-matched-a6e5ef40-457a-4b21-bd10-b3642f6d7ad6.json` has SHA-256 `46cd296854ec667f1e41e08b71a800c2736e7c6a89956b7a1b8c5435e436b4cf`. Working tree at `033aa2bf7658cc945b44b6f51cc022ae695c3007` with input digest `76720fb435cdc2cfdcfe35962acf8c1a1a95adeeb76fa31b0723984e542a6ec4`. No assets retained.

## Exact manual reproduction

This separate measurement uses only the existing, identified tool. It is outside default targets. If that exact binary is absent, leave this comparison unavailable. From the checkout, use the following in an ordinary device-free environment. The JSON on stdout includes hashes, metadata and per-process samples.

```sh
PYTHONPATH=tests python3 -B - <<'PY'
"""Manual synthetic run from the checkout with PYTHONPATH=tests."""
import hashlib, json, math, os, re, resource, struct, subprocess, tempfile, time
from pathlib import Path
from codec_frames import compare_pcm, flac_info, ogg_info

exe = Path("/usr/bin/ffmpeg")
if not os.geteuid() or os.path.lexists("/dev/snd") or not __debug__:
    raise SystemExit("ordinary offline account and checked assertions required")
digest = hashlib.sha256(exe.read_bytes()).hexdigest()
assert digest == "ed16af623947494a72e284b6eb8ff225f2da22b38b5d5069c2fd4b4ba3384e41"
version = subprocess.check_output([exe, "-version"], timeout=5, env={}).decode().splitlines()[0]


def source(rate, bits):
    scale = (1 << (bits-1))-1
    result = bytearray()
    for n in range(rate+1):
        t = n/rate
        a = int(scale*.46*math.sin(2*math.pi*(133*t+8000*t*t)))
        b = int(scale*.31*math.cos(2*math.pi*(11000*t-4900*t*t)))
        if n in (0, rate//2, rate):
            a, b = ((-scale-1, scale) if n == 0 else (1, -1))
        for value in (a,b):
            result.extend(value.to_bytes(bits//8, "little", signed=True))
    return bytes(result)


def process(data, input_args, output_args):
    cmd = [exe, "-v", "info", "-nostdin", "-nostats", "-benchmark", "-hide_banner",
           "-cpuflags", "0", "-filter_threads", "1", "-threads", "1",
           "-protocol_whitelist", "pipe", *input_args, "-i", "pipe:0",
           "-threads", "1", "-map_metadata", "-1", "-bitexact", *output_args, "pipe:1"]
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    start = time.monotonic_ns()
    r = subprocess.run(cmd, cwd=root, env={}, input=data, capture_output=True, timeout=6, check=True)
    wall = (time.monotonic_ns()-start)/1e6
    after = resource.getrusage(resource.RUSAGE_CHILDREN)
    u = (after.ru_utime-before.ru_utime)*1000
    s = (after.ru_stime-before.ru_stime)*1000
    hwm = int(re.search(rb"maxrss=(\d+)kB",r.stderr)[1])
    assert len(r.stdout) <= 2**23 and hwm > 0
    return r.stdout, dict(wall_ms=wall, user_ms=u, system_ms=s, cpu_ms=u+s, peak_kib=hwm,
                          minor=after.ru_minflt-before.ru_minflt, major=after.ru_majflt-before.ru_majflt,
                          voluntary=after.ru_nvcsw-before.ru_nvcsw, involuntary=after.ru_nivcsw-before.ru_nivcsw)


def exercise(rate, bits, kb=0):
    raw = source(rate,bits)
    fmt = f"s{bits}le"
    header = ["-f",fmt,"-ar",str(rate),"-ac","2"]
    packed = ["-f",fmt]
    target = (["-c:a","libopus","-b:a",str(1000*kb),"-vbr","off","-frame_duration","20",
               "-page_duration","20000","-f","opus"] if kb else ["-c:a","flac","-f","flac"])
    encoded = ["-f","ogg" if kb else "flac"]
    blob = process(raw,header,target)[0]
    pcm = process(blob,encoded,packed)[0]
    row = dict(hz=rate, bits=bits, kbps=kb, stored=len(blob), raw=len(raw),
               bps=len(blob)*8*rate/(rate+1), source=hashlib.sha256(raw).hexdigest(),
               encoded=hashlib.sha256(blob).hexdigest(), decoded=hashlib.sha256(pcm).hexdigest())
    if kb:
        row.update(ogg_info(blob,rate+1))
        again = process(pcm,header,target)[0]
        ogg_info(again,rate+1)
        twice = process(again,encoded,packed)[0]
        row["tandem"] = compare_pcm(raw,twice,bits,lossless=False)
        # Remove one complete data page, keeping every other byte unchanged.
        pos = 0
        for i in range(24):
            n = blob[pos+26]
            stop = pos+27+n+sum(blob[pos+27:pos+27+n])
            if i == 23:
                missing = blob[:pos]+blob[stop:]
            pos = stop
        try:
            ogg_info(missing,rate+1)
        except ValueError as e:
            assert str(e) == "Ogg page order"
        else:
            raise AssertionError("page loss accepted")
        damaged = process(missing,encoded,packed)[0]
        row["loss_frames"] = len(damaged)//4
        assert len(damaged) == len(raw)-960*4
    else:
        try:
            row["flac"] = flac_info(blob,rate,bits,rate+1)
        except ValueError as e:
            assert bits == 32 and str(e) == "FLAC precision" and pcm != raw
            row["failure"] = str(e)
            row["flac"] = flac_info(blob,rate,24,rate+1)
    row.update(compare_pcm(raw,pcm,bits,lossless=not kb and "failure" not in row))
    trimmed = process(blob,encoded,["-ss","0.1",*packed])[0]
    row["trim_exact"] = trimmed == pcm[(rate//10)*(bits//4):]
    if rate == 48000 and bits == 16:
        # Measure the two external processes against the same tool doing
        # raw-to-raw copies. Include startup. Verify all four outputs.
        def pair(mode):
            if mode == "control":
                a, enc = process(raw,header,packed)
                b, dec = process(a,header,packed)
                assert a == b == raw
            else:
                a, enc = process(raw,header,target)
                b, dec = process(a,encoded,packed)
                assert a == blob and b == pcm
            return dict(encode=enc,decode=dec)
        order = ("control","codec")
        samples = [{k:pair(k) for k in order[::1 if i%2 == 0 else -1]} for i in range(RUNS+2)]
        row.update(warmup=samples[:2],observations=samples[2:])
    return row


RUNS = 30
result = dict(version=version, binary=digest, load_before=os.getloadavg(),
              start=time.strftime("%FT%TZ",time.gmtime()), runs=RUNS)
with tempfile.TemporaryDirectory() as root:
    result["flac"] = [exercise(f,b) for b in (16,24,32) for f in (44100,48000,88200,96000)]
    result["opus"] = [exercise(48000,16,k) for k in (64,96,128,192)]
    assert not os.listdir(root)
result["load_after"] = os.getloadavg()
print(json.dumps(result,allow_nan=False))
PY
```
