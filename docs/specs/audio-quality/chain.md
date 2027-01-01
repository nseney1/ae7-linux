# Checking the words after processing

**2027-01-01 UTC.** The tests starting at `1d97d408f1e25bae9f3cb8e0bb97abced16230fa` now compare a short serial render against independently packed stereo words. This is an in-memory experiment. It has no destination for processed audio. The [private file experiment](private-delivery.md) includes only the dry renderer. The CLI and `ae7.analysis.v1` are unchanged.

## Failures and controls

* The first one-frame impulse returned 1 and `invalid fixture`. Run `python3 -B tests/render.py Bypass.test_final_chain_impulse` to repeat the positive case. One negative S32 endpoint at FL now gives five exact S16 frames with FL peak 0.3125 and silent FR. The complete [render suite](../../../tests/render.py) covers 72 equal-rate width and tail combinations and 24 unequal-rate cases with linked dynamics and dither. Every comparison verifies the actual byte count and every byte. Changing the last byte of the oracle fails.
* Both dry and processed comparison processes initially timed out on SIGINT while waiting for the oracle. The blocked mask outlived computation. Both now release the signal descriptor and restore the caller's mask before writing the marker or reading the independent bytes. Tests interrupt at the OS boundary during input, calculation and blocked comparison. This check does not bound cancellation inside a kernel operation.
* A two-frame test caught an ambiguous delay field. The summary now distinguishes the FIR delay in input frames, conversion delay in ticks, tick frequency in Hz and maximum converter lookahead in input frames. One changed low bit of the last input with restored mtime left all independently calculated output bytes identical. Both dry and processed comparisons refused the changed source after the snapshot.
* Changing the plan, order, block size, dither seed, tail, target or destination after freezing also failed. Duplicate or unknown keys, unsupported stages, conflicting settings, budgets and any request for protection are rejected before reading a source. No test sends these options to a live path.

## Method and bounds

The [test plan](../../../tests/chain.blood.in) accepts only an explicit FL/FR description of at most 1024 bytes, with zero initial state, and this order.

1. Divide by two, then apply the direct five-tap FIR `[-1, 4, 10, 4, -1] / 16`. Full retains N + 4 frames. Aligned removes two from each end before subsequent processing. Unit input implies a magnitude bound of 0.625 here. No such bound is assumed after conversion.
2. If selected, use the larger absolute sample to drive the same reduction on both channels. The fixture threshold is −20 dBFS, the ratio is 4 to 1, the knee width is 6 dB and the time constants are 1 and 10 ms. No makeup gain. Test blocks of 1, 7, 64 and 256 frames preserve state.
3. Only a rate change invokes the [polyphase converter](../../../tests/resample.blood.in). Use binary64 throughout. For output/input = P/Q in lowest terms, generate ceil(kept × P/Q) aligned frames. Apply the converter delay in the index and report the shift. Equal rates skip the converter with zero extra delay.
4. [Round once](../../../tests/quantize.blood.in) to nearest, ties to even. Triangular dither is optional for an explicit reduction in original integer precision only. Use distinct fixed seeds, one state per channel. Reject a word outside the allowed range. Preserve valid 24-bit sign extension when packing. Measure both sample peaks and the [finite reconstructed peaks](../../../tests/peaks.blood.in) on the resulting integer words at the actual destination rate. Every report says `qualified=false`. The [earlier under-read](peak-budget.md) remains disqualifying.

The [independent reference](../../../tests/chain_reference.py) accumulates integer tap products before scaling, uses a different envelope recurrence, sums the converter chronologically with `math.fsum`, indexes each random draw by position, rounds fractions and scatters the final peak convolution. The greatest absolute differences in the six measured cases were 1.67 × 10⁻¹⁶ for peak fraction and 6.04 × 10⁻¹⁴ dB for minimum gain. For the 96000→44100 case the output comprised 3764 frames. The converter reported 51200 ticks at 14112000 Hz and at most 349 input frames of lookahead. FR peaked at 0.176910 in the stored samples and 0.182368 on the reconstruction grid.

Both input and output stop at 8193 frames. Each wide stereo integer array and packed result needs at most 65544 payload bytes. The full filtered sides need at most 131152 bytes together. A retained binary64 stereo array needs at most 131088. At most 102401 converter coefficients need 819208 bytes, plus phase sums and history. These separate payload limits exclude runtime, allocator and test harness overhead. They are independent of the ten-second analysis limit. No real-time guarantee or acoustic inference follows.

## Process cost

Date and time on the host were 2027-01-01 05:14:47 to 05:14:54 UTC. Mint 22.3, Linux 7.0.0-56-generic, i9-9900K, 16 available CPUs, CPU 0 reporting powersave, Blood 0.0.29 generic, Clang 19.1.1 and Python 3.12.3. One-minute load at start and end was 6.86 and 7.35. Render executable SHA-256 `f730f6f3f59ee793f95a13c4bfbd0230949cd915d7f43c2019da48ed41506001`, profiling fixture `fb35e4d4d729c857991fd852b56e0d785a7ef13288ea0ea803a87b21580c592f`. The builder rejects ALSA imports. Both sides use the same preloaded resource probe. No transfer counters or stream logs were observed.

Each row lists **dry / processed**, after two warm-up pairs and 30 alternating measured pairs. Rates in Hz, widths in bits, last number in input frames. CPU includes child user and system time. Δ is median paired CPU difference. MAD is the median absolute deviation. Elapsed p95 uses nearest rank. Times in ms include launch, reading, computing, receiving the independently prepared bytes, rechecking, reporting and teardown. Linux VmHWM gives each process's peak RSS. Oracle and build work are excluded. Output lengths, summaries and pipe traffic can differ. The timing difference cannot be attributed solely to arithmetic.

| Hz, bits × frames | Median CPU | Δ CPU | CPU MAD | Elapsed p95 | Maximum elapsed | Maximum peak KiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 48000→48000 32→16 × 1 | 0.983 / 1.023 | 0.035 | 0.154 / 0.105 | 1.527 / 1.492 | 1.574 / 2.333 | 2704 / 2720 |
| 48000→48000 32→16 × 257 | 1.204 / 1.395 | 0.175 | 0.143 / 0.152 | 1.978 / 2.849 | 2.049 / 2.909 | 2716 / 2724 |
| 88200→88200 16→16 × 4097 | 1.191 / 3.697 | 2.501 | 0.066 / 0.184 | 1.668 / 4.255 | 1.778 / 4.347 | 2776 / 2880 |
| 44100→44100 32→32 × 8189 | 1.304 / 6.041 | 4.739 | 0.081 / 0.118 | 1.843 / 7.217 | 1.849 / 10.196 | 2928 / 3092 |
| 96000→44100 24→16 × 8193 | 1.306 / 13.664 | 12.370 | 0.101 / 0.808 | 1.919 / 18.414 | 2.161 / 21.127 | 2964 / 3896 |
| 44100→96000 32→24 × 3759 | 1.043 / 9.975 | 8.943 | 0.083 / 0.179 | 1.439 / 12.168 | 1.635 / 12.339 | 2840 / 3808 |

Across the measured processes there were 64904 minor and two major faults, 406 voluntary and 119 involuntary switches. One short run cannot estimate rare tails. The costs and observed peak differences give no reason to enable processing implicitly. Local raw observations are in `build/chain-pairs-5227e020-316d-40c0-b9ac-78b6d39c9c26.json`, SHA-256 `e9220dee739000c790de50b4ff774963ec3c94f589abcabdcea0b61feefa2664`.

## Repeat with generated data

Run from the repository root in the isolated ordinary account. The script prints the full observations including inputs by digest, exact settings, independent summaries and separate warm-ups. Keep them local.

```sh
set -eo pipefail
test ! -e /dev/snd
test "$(id -u)" -ne 0
export BLOOD_JOBS=2
make build/version.blood build/analysis_io.so build/pcm.so
python3 -B tests/render.py
python3 -B tests/export.py
PYTHONPATH=tests python3 -B - <<'PY'
from pathlib import Path
import hashlib, json, os, resource, subprocess, tempfile, time
from chain_reference import input_frames, pack, reference
from quality_build import build, ROOT
from quality_cost import compare, sha
from render import chain, plan

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    binary = build(root, "render")
    profile = root/"profile"
    env = dict(LD_PRELOAD=str(ROOT/"build/pcm.so"), AE7_CASE="",
               AE7_PROFILE="profile", AE7_PCM_LOG="streams")
    data = dict(binary=sha(binary), probe=sha(ROOT/"build/pcm.so"), start=time.time(),
                load=os.getloadavg(), rows=[])
    for fi, fo, n, src, dst, linked, tail in (
        (48000,48000,1,32,16,False,"full"), (48000,48000,257,32,16,True,"full"),
        (88200,88200,4097,16,16,True,"aligned"), (44100,44100,8189,32,32,False,"full"),
        (96000,44100,8193,24,16,True,"aligned"), (44100,96000,3759,32,24,True,"full")):
        fmt = {16:"S16_LE",24:"S24_IN32_LE",32:"S32_LE"}
        source = dict(rate_hz=fi, frames=n, format=fmt[src])
        frames = input_frames(n, fmt[src])
        raw = pack(frames, fmt[src])
        (root/"source").write_bytes(raw)
        dry = plan(**source)
        stages = ["half","fir5"] + ["linked"]*linked + ["convert"]*(fi!=fo) + ["quantize"]
        trial = chain(**source, stages=stages, tail=tail, output_hz=fo, output_format=fmt[dst],
                      dither="tpdf" if linked and src>dst else "none",
                      seeds=[7,83] if linked and src>dst else [])
        ref, summary = reference(json.loads(trial), frames)
        observed = {"control":f"frozen\nequal {len(raw)}\n".encode()}
        def sample(name):
            args, oracle = (["compare",dry,dry],raw) if name=="control" else (
                ["compare-chain",trial,trial],ref)
            profile.write_bytes(b"")
            before = resource.getrusage(resource.RUSAGE_CHILDREN)
            start = time.perf_counter_ns()
            r = subprocess.run([binary,*args],input=oracle,cwd=root,env=env,
                               capture_output=True,timeout=5)
            wall = (time.perf_counter_ns()-start)/1e6
            after = resource.getrusage(resource.RUSAGE_CHILDREN)
            counters = list(map(int,profile.read_bytes().split()))
            assert counters[0]>0 and counters[1:]==[0]*6 and not (root/"streams").exists()
            assert (root/"source").read_bytes()==raw and (r.returncode,r.stderr)==(0,b"")
            if name not in observed:
                marker,line = r.stdout.splitlines()
                result = json.loads(line)
                assert marker==b"frozen" and result.keys()==summary.keys()
                for k,v in summary.items():
                    if k=="peak":
                        assert all(abs(a-b)<=1e-11 for a,b in zip(result[k],v,strict=True))
                    elif k=="minimum_db":
                        assert abs(result[k]-v)<=1e-11
                    else:
                        assert result[k]==v
                observed[name] = r.stdout
            assert r.stdout==observed[name]
            def diff(k):
                return getattr(after,"ru_"+k)-getattr(before,"ru_"+k)
            return dict(cpu_ms=1000*(diff("utime")+diff("stime")),wall_ms=wall,
                        peak_kib=counters[0],minor=diff("minflt"),major=diff("majflt"),
                        voluntary=diff("nvcsw"),involuntary=diff("nivcsw"))
        row = compare(30,f"{fi}→{fo} {src}→{dst} × {n}",sample)
        row.update(plan=json.loads(trial),summary=summary,source=hashlib.sha256(raw).hexdigest(),
                   packed=hashlib.sha256(ref).hexdigest(),actual=json.loads(observed["trial"].splitlines()[1]))
        data["rows"].append(row)
    data.update(end_load=os.getloadavg(),end=time.time())
    print(json.dumps(data))
PY
```
