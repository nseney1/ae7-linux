# Reusing the input chunk

## Question and decision rule

**2027-01-01 UTC, Q15.** The [allocation study](allocations.md) identified 235 temporary byte buffers for the 960000-frame files. The current [snapshot reader](../../../src/samples.blood) allocates the exact-length result of each positional read independently. Does reusing that capacity reduce total work without losing any guard, changing the source, increasing live memory or weakening error handling?

This is a test-only experiment. Keep the existing reader and single owner as the control. Work on generated files and linked or preloaded boundaries on the ordinary account without sound devices. Do not change the shipping command, schema, package code or raw ALSA diagnostics. Reuse only the input scratch buffer. Keep the full immutable snapshot, transfer recheck, marker precedence, signed 24-bit validation, chunk size, interrupt checks and every existing conversion. Do not keep a view across a buffer update.

The installed Blood 0.0.29 toolchain describes `std.sys.Fs.read_at`, `std.bytes.Bytes.clear` and `std.bytes.Bytes.view_of` via `blood show --docs`. Check the positional read, offset limits and EOF error against `std.sys.Fs.read_exact_at`. In the disposable reader, begin with an empty growable buffer. Clear it at each chunk, append at explicit offsets until the current length reaches the expected number of bytes, then use just that filled span. A short final chunk must never inherit input from earlier in the file. The storage can be reused only after all reads of that span are complete.

1. Require a new comparison through [the measurement runner](../../../tests/reader_cost.py). Keep the earlier 26 wide-file transfers, signed guard combinations, marker placements and short tails. Add successful read retries, short input at the OS boundary, unexpected EOF, file replacement, changed metadata, close failure, cancellation and output failure. Test these against the original bytes, result and exact error. Include generated input smaller than one chunk, a full chunk, a new chunk with a single frame and the maximum length. Include 16, 24 and 32 significant bits.
2. Compare the actual heap counts using the same profiler and checksum controls as the [allocation study](allocations.md). Require one retained input buffer allocation per successful multi-chunk file in the trial. Keep snapshot allocation and output unchanged. Report cumulative bytes and simultaneously live peak separately. A fall in cumulative allocation alone is insufficient to lower the resident-memory budget.
3. Time complete processes only after correctness. Use the same generic CPU, toolchain, tests and alternating paired design as the [signed-range experiment](snapshot.md#signed-24-bit-range-and-carrier-order). Predeclare the [original CPU, elapsed p95 and VmHWM criteria](native-cost.md#scalar-trial-conditions) for the two target cases and all other successful and refused workloads. Run 30 pairs per workload after two warm-ups, all on an otherwise idle project checkout. Repeat with 100 fresh pairs if every condition passes. Keep every failure and interval. No timing assertions in the tests and no automatic selection of any variant.

## Measurements on 2027-01-01 UTC

The first two [comparison tests](../../../tests/cpu_tests.py) received the unrecognized option `--reuse`. After implementing the comparison, a third test reassigned the reported temporary buffer to another site without changing the allocation totals. The runner still exited 0. The original checks ran after timing and only in the tests. Now the runner itself requires one trial buffer, the expected control chunk count, matching non-buffer sites, no recorded buffer copies, no allocated blocks at exit and agreement with an independent replay. The altered reply exits 1 without a report. All three tests passed, then the complete 22-test CPU audit passed.

The [trial](../../../tests/reader_cost.py) used one retained Blood byte buffer. A successful short read advances both the file offset and the filled span by the returned count. A zero-length read with bytes outstanding is still an unexpected EOF. Both programs agreed on 36 I/O checks across the three widths and on 26 accepted wide transfers, including an isolated final frame. The 12 preview maxima, both byte orders, 36 marker placements, eight scalar tails and 64 one-bit changes were unchanged. Signed checks covered 32 competing errors in one chunk, 16 in distinct chunks, 64 near markers and four valid low-word matches. These are synthetic fixtures.

### Reproduce the paired runs

Use the device-free environment of the [allocation study](allocations.md) with Blood 0.0.29, Clang 19.1.1, generic x86-64 and the existing ALSA 1.2.11. The processor was an i9-9900K with 16 allowed logical CPUs on kernel 7.0.0-56-generic. The governor read powersave and the energy preference balance_performance. The stack limit was 8388608 bytes, the open-file limit 4096 and CPU, data and address space had no finite soft limits. Cgroup limits were unavailable. Neither host policy nor system audio was changed. The clock was CLOCK_MONOTONIC, nominal resolution 1 ns.

```sh
set -eo pipefail
test ! -e /dev/snd
test "$(id -u)" -ne 0
export BLOOD_JOBS=2
make build/ae7 build/pcm.so build/sound.so build/analysis_io.so
python3 -B tests/reader_cost.py --reuse --runs 30
python3 -B tests/reader_cost.py --reuse --refusals --runs 30
```

The [input digest](../progress.md#inputs-and-offline-verification) was `016bc0ac2d13f5221e1b17106e553594e60c60785623060b2c18df992e76731f` before and after the run. The working tree was based on `d6473e0b3a5fc7ce13ec32364fabd638a7ef04c1` with the later test changes present. The `--refusals` comparison used the same verified binaries. Its eight cases did not rerun the heap checks. No project suite ran during these measurements. The host was shared. The successful workloads began at 09:31:41 UTC with one-minute load 12.11 → 11.05. The refusals began at 09:32:15 with 10.88 → 10.57.

| Artifact | SHA-256 |
| --- | --- |
| Control CLI | `716196a7942e0a3c1c3ece664708ddb3ff7d3e0522abfd1ffe527095b430cce8` |
| Trial executable | `ff9731df18ff24b496c2b672c3ebc71c4d3754c6a44867a6fc1462d1b0e7efdd` |
| Process observer | `406fd57b1d6d9842a2a9ae878b32336255d933e7d789344478d58b0abd58f8d0` |
| Control fixture | `6d7a7418cc8e6bf47cb40c27889fed55a4bbd7099e2ed449da4fbab5cc51d886` |
| Fault injector | `dd24af6f57dedbd06f54c6cee3e0a8d9d5960085561595b5281f04e0891087ae` |
| Local `build/reuse-ok-28e3f740-572d-4a00-b786-afbb63ac2628.json` | `4c26f1d44b7acfc56f21e794dacfdba4f31363fe0da530b461fe7c86086ee5ea` |
| Local `build/reuse-fail-95915d77-5ef6-4fb0-8e8d-3f18cbd6b4ba.json` | `364383b620269b970c19219f88490e203228ab179660b753c18cabac3da1c53d` |

### Heap activity

For each 96000 Hz file repeat opposite signed endpoints up to the final (+1, −1) pair. Entries show control / trial. Heap byte counts are from separate profiling launches. They exclude unobserved allocations and operating system costs.

| Bits | Frames | Allocations | Cumulative bytes | Peak live bytes | Bytes saved |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 16 | 1 | 11 / 11 | 2308 / 2308 | 1276 / 1276 | 0 |
| 16 | 4096 | 11 / 11 | 35002 / 35002 | 33120 / 33120 | 0 |
| 16 | 4097 | 12 / 11 | 35079 / 35007 | 33124 / 33124 | 72 |
| 16 | 960000 | 245 / 11 | 7684112 / 3858624 | 3856736 / 3856736 | 3825488 |
| 24 | 1 | 11 / 11 | 2317 / 2317 | 1285 / 1285 | 0 |
| 24 | 4096 | 11 / 11 | 67779 / 67779 | 65888 / 65888 | 0 |
| 24 | 4097 | 12 / 11 | 67858 / 67786 | 65896 / 65896 | 72 |
| 24 | 960000 | 245 / 11 | 15364119 / 7715015 | 7713120 / 7713120 | 7649104 |
| 32 | 1 | 11 / 11 | 2312 / 2312 | 1280 / 1280 | 0 |
| 32 | 4096 | 11 / 11 | 67780 / 67780 | 65888 / 65888 | 0 |
| 32 | 4097 | 12 / 11 | 67860 / 67788 | 65896 / 65896 | 72 |
| 32 | 960000 | 245 / 11 | 15364120 / 7715016 | 7713120 / 7713120 | 7649104 |

### Timing and memory

Each cell lists control / trial, except the median paired CPU change and its 10th to 21st ordered differences, trial minus control. Times are ms. Use two alternating warm-up pairs followed by 30 alternating observations per case. Elapsed p95 is the 29th observation in increasing order. Maximum KiB uses Linux VmHWM. These include startup, work and exit. The [native control descriptions](native-cost.md) and [refusal cases](snapshot.md) apply unchanged. Short and period are simulated transfer sizes. All six accepted transfers matched the independently generated per-format bytes at both sizes.

| Workload | Median CPU | Paired CPU change | CPU MAD | Median elapsed | p95 elapsed | Max elapsed | Max KiB | Missed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| startup | 1.3415 / 1.3350 | +0.0055 (-0.0350 to +0.0570) | 0.0915 / 0.0945 | 1.5517 / 1.5330 | 2.3506 / 2.2869 | 2.7096 / 2.4216 | 2816 / 2816 | none |
| one | 1.2475 / 1.2265 | -0.0055 (-0.0420 to +0.0320) | 0.0625 / 0.0665 | 1.4051 / 1.3794 | 1.5327 / 1.6392 | 1.5706 / 1.6767 | 3012 / 3004 | none |
| tail | 1.3420 / 1.3705 | +0.0050 (-0.0460 to +0.0470) | 0.1355 / 0.1080 | 1.5027 / 1.5391 | 1.8065 / 1.6830 | 5.1860 / 1.9758 | 3068 / 3064 | none |
| second | 2.2405 / 2.3165 | +0.0645 (+0.0200 to +0.1190) | 0.1005 / 0.2005 | 2.4170 / 2.4926 | 3.3332 / 3.5348 | 3.3692 / 3.5948 | 3452 / 3396 | CPU |
| silence | 19.0545 / 19.2425 | +0.1480 (-0.1490 to +0.5130) | 0.2475 / 0.2310 | 19.2458 / 19.4621 | 32.2321 / 34.7461 | 32.7881 / 38.3113 | 10540 / 10536 | none |
| full | 24.9595 / 25.1965 | +0.5140 (+0.3110 to +0.7950) | 0.6050 / 0.4810 | 25.1770 / 25.3766 | 30.6345 / 32.2531 | 33.3004 / 39.0438 | 10540 / 10532 | none |
| prefix | 12.8415 / 12.4800 | -0.4110 (-0.4900 to -0.3560) | 0.1350 / 0.1295 | 13.0464 / 12.6796 | 13.6198 / 13.6539 | 13.7223 / 15.5383 | 6776 / 6768 | none |
| wide24 | 24.1625 / 25.0535 | +0.8150 (+0.4140 to +0.9930) | 0.3345 / 0.2265 | 24.3886 / 25.2953 | 34.8303 / 29.1183 | 35.4331 / 33.1312 | 10548 / 10536 | CPU |
| status | 1.1830 / 1.1985 | +0.0155 (-0.0050 to +0.0410) | 0.0400 / 0.0465 | 1.3189 / 1.3484 | 1.4736 / 1.6324 | 1.4935 / 1.8205 | 3664 / 3640 | none |
| duplex short | 6.2235 / 6.1615 | -0.0430 (-0.1620 to -0.0090) | 0.1315 / 0.0905 | 6.3920 / 6.3286 | 6.7399 / 6.6520 | 6.9315 / 6.6972 | 4072 / 4060 | none |
| duplex period | 5.2185 / 5.2215 | -0.0185 (-0.0780 to +0.0330) | 0.0690 / 0.1020 | 5.4008 / 5.4067 | 5.7300 / 5.5879 | 6.7241 / 5.5948 | 4068 / 4068 | none |
| preview24 | 10.9450 / 11.6050 | +0.8655 (+0.2940 to +1.3960) | 0.4675 / 0.3065 | 11.1181 / 11.7980 | 16.2532 / 14.7081 | 17.2575 / 15.1554 | 11420 / 11420 | CPU |
| program16 short | 36.8810 / 36.5080 | -0.4140 (-1.0520 to -0.1980) | 0.9430 / 1.1165 | 37.0713 / 36.7080 | 45.4893 / 51.0916 | 48.5345 / 53.4391 | 7808 / 7808 | elapsed |
| program16 period | 18.5095 / 18.0395 | -0.7220 (-0.9430 to -0.0370) | 0.2860 / 0.4790 | 18.7188 / 18.2060 | 19.4686 / 22.0767 | 19.4995 / 25.0811 | 7820 / 7804 | elapsed |
| program24 short | 43.3065 / 44.8025 | +1.2745 (+0.6070 to +2.4690) | 1.4440 / 1.6210 | 43.5196 / 44.9806 | 59.8346 / 60.3817 | 64.2989 / 60.4519 | 11572 / 11572 | CPU |
| program24 period | 22.9330 / 24.2055 | +1.3150 (+0.9310 to +1.6090) | 0.2405 / 0.4130 | 23.1107 / 24.4021 | 30.9196 / 29.0396 | 30.9977 / 32.6931 | 11572 / 11576 | CPU |
| program32 short | 39.6240 / 40.2410 | +0.4425 (-0.4290 to +0.9900) | 0.6265 / 0.7705 | 39.8134 / 40.4286 | 42.2742 / 41.5653 | 42.3838 / 64.0291 | 11576 / 11568 | none |
| program32 period | 21.5190 / 22.0570 | +0.7095 (+0.4710 to +0.8470) | 0.6835 / 0.4655 | 21.7418 / 22.3901 | 22.8388 / 24.5058 | 23.5271 / 24.7506 | 11572 / 11576 | none |
| size | 1.0405 / 1.0610 | +0.0180 (+0.0000 to +0.0510) | 0.0395 / 0.0495 | 1.2420 / 1.2617 | 1.3290 / 1.5034 | 3.0753 / 1.7285 | 2944 / 2936 | none |
| head | 1.0880 / 1.0935 | -0.0015 (-0.0150 to +0.0170) | 0.0265 / 0.0420 | 1.2896 / 1.2949 | 1.3849 / 1.4364 | 1.5609 / 1.6163 | 3024 / 3028 | none |
| last | 9.4545 / 10.3395 | +0.8680 (+0.7920 to +0.9490) | 0.1215 / 0.1480 | 9.6471 / 10.5645 | 10.0972 / 10.9852 | 10.2015 / 11.0915 | 10508 / 10536 | CPU |
| marker | 0.9635 / 0.9965 | +0.0140 (-0.0040 to +0.0480) | 0.0355 / 0.0430 | 1.1212 / 1.1520 | 1.2311 / 1.3662 | 1.5341 / 1.5571 | 3036 / 3056 | none |
| io | 1.0285 / 1.0390 | +0.0225 (-0.0110 to +0.0520) | 0.0370 / 0.0405 | 1.1880 / 1.2087 | 1.3860 / 1.5129 | 1.4412 / 1.5914 | 2980 / 2972 | CPU |
| interrupt | 1.0285 / 1.0365 | +0.0030 (-0.0220 to +0.0160) | 0.0205 / 0.0205 | 1.1920 / 1.1892 | 1.2903 / 1.3136 | 1.3143 / 1.3413 | 3116 / 3096 | none |
| calculation | 9.4350 / 10.3180 | +0.8745 (+0.7720 to +0.9210) | 0.1225 / 0.0860 | 9.6364 / 10.5188 | 9.9290 / 10.8282 | 9.9665 / 10.8652 | 10584 / 10560 | CPU |
| swap | 9.3345 / 10.2210 | +0.8120 (+0.7050 to +0.8940) | 0.1510 / 0.0510 | 9.5414 / 10.4159 | 14.9893 / 10.7429 | 18.1341 / 10.7722 | 10500 / 10492 | CPU |

Across 780 measured pairs control / trial totals were 811331 / 811511 minor faults, 0 / 0 major faults, 785 / 782 voluntary and 406 / 385 involuntary switches. See the retained observations for each user and system CPU component and the two initial pairs. This single host and small number of process starts cannot establish scheduler tails or portable speed.

**Keep the existing reader.** The longest input used 11 instead of 245 allocations, saving 7649104 cumulative bytes on wide sources. Peak live bytes were identical in all 12 comparisons. None of the process peaks exceeded the permitted increase. However, 11 of the 26 workloads missed at least one criterion. The median paired CPU changes were +0.8655 ms for preview and +0.8150 ms for full signed 24-bit analysis. Both intervals excluded a saving. Their p95 elapsed improvements do not resolve the additional CPU. The two 16-bit fixture transfers missed the elapsed limit. This failed the predeclared screen, so there was no 100-pair adoption run. No additional memory budget or production change follows.
