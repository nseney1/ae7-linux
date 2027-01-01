# Allocation accounting for the offline analyzer

## Scope and limits

**2027-01-01 UTC, Q15.** The [initial timings](../../performance.md#file-analysis-cost) observed process memory and bounded the two-channel sample payload. They left heap activity and the cost of the memory observer open. Resolve those locally for the CLI and the same snapshot-validation control. Use the existing toolchain, generated files only and an ordinary account without host sound devices. Keep the user-facing summary, processing, guards and production build unchanged.

Blood 0.0.29 has allocation support in `blood profile --bin`. Consult `blood guide perf`, `blood profile --help` and `blood show --docs std.perf.heap_allocs std.perf.heap_bytes std.perf.buffer_copies` on this toolchain. The byte count is cumulative Blood heap activity. Live heap peak counts tracked blocks simultaneously live. The copy count uses Blood's buffer operation definition. None of these counts includes every machine load, store, libc allocation, kernel copy or mapped page. Linux VmHWM is a separate maximum resident measurement.

Three exploratory synthetic probes used a single frame, a 4097-frame tail and a full 960000-frame S32 file. The last reported 245 allocations, 15364101 cumulative bytes, 7713120 peak live bytes and no counted buffer copy. The largest sites were a 7680008-byte snapshot and 235 temporary buffer allocations. These observations motivate the checks below. The other files still need independent confirmation.

## Method before the grid

1. Require a separate test program to profile both unmodified binaries, identify them and compare their output on the [26 generated inputs](analysis-grid.md) at all supported source rates and widths. Start with the two silent frames and a file with a final partial chunk. Keep the earlier [integer energy reference](../../../tests/energy.blood.in) independent. Reject malformed requests, changing outputs, missing counters, lost records, nonzero exit, incomplete profiles and input side effects. Retain no arbitrary paths, profiler strings, method output or source bytes in the report.
2. Run both commands directly with fixed relative names. Verify the frame count and transfer-scale peak of the control and the complete CLI summary against Python. Repeat the profile separately. Compare the profiler's output checksum to a replay of the known bytes using the same profiler and the existing `cat` utility. A control with the bytes repeated twice must differ. Check every timed output directly as well. The checksum cross-check alone is insufficient for byte equality.
3. Record allocation count, cumulative bytes, buffer copy count, peak live bytes and live count and bytes at exit. Require runtime site totals to reconcile. Aggregate separately for snapshot, byte buffers, energy functions, summary and encoding, signal management, arguments and the remainder. These are reported sites, subject to compiler attribution. Test whether the accumulation functions have any attributed allocation and whether source-buffer counts grow with chunk count. Check the same files with both methods. Account for all output differences before drawing conclusions.
4. Keep profiling outside timing. An isolated trace on this build observed **five** target launches even with `--runs 1 --warmup 0`. The outer sandbox denied tracing. Repeating under a private bubblewrap namespace with no host devices or network showed the repeated launches and a separate `time` process. Do not infer one-pass CPU from the whole profiling invocation.
5. Use the existing [single-process method](../../../tests/analysis_cost.py) to compare instrumented validation and analysis. In a second set, keep the CLI and its inputs fixed and compare with and without the preloaded VmHWM observer. Report the observer's own cost separately. Do not subtract independent timing series or assign a process peak to the unobserved arm. Use two alternating warm-up pairs and 30 measured pairs per case and comparison, retaining every observation and all failures. Compare output, interruption and files independently of elapsed time. No concurrent project builds during timings.
6. Summarize per workload in ms and KiB. Give medians, median absolute deviation, elapsed nearest-rank p95 and maximum. For paired CPU give the median and 10th to 21st ordered differences. Preserve fault and switch counts. Treat an observer effect beyond the [non-target comparison limits](native-cost.md#scalar-trial-conditions) as consequential. Flag uncertainty when the interval reaches outside the acceptable range. No performance cutoff in tests. No optimization or portable speed claim follows.

## Observations on 2027-01-01 UTC

The first [subprocess test](../../../tests/analysis_cost.py) exited 2 because the comparison runner was absent. The [new runner](../../../tests/analysis_memory.py) first accepted a profiler reply naming a different executable. It checked output and counters without checking the returned target. After adding path, build mode and size checks it refused this reply, dropped allocations, contradictory copy counts and a changed site's byte count without publishing any part of the reply. All four cost tests passed. The profiler remains a trusted tool. These checks cannot prove the provenance of an arbitrary report.

A first run with two pairs per workload ran concurrently with other tests. Use only its functional results. A fresh 30-pair run with no concurrent project build produced the same allocation table. The 26 files totaled 9298166 frames. Both methods preserved their inputs and gave the expected outputs through 104 additional cancellation and failed-emission checks. No raw samples, dynamic labels or paths from the subprocess appear in the results. The duplicate-output replay check doubled the expected line and produced a different checksum in every case.

| Component | SHA-256 |
| --- | --- |
| Working inputs based on `74b4f8b7e926ed4d4d313b47b1ab26361db14a60` | `9b21144b248d1c77496fef321a0490d92edb371bc711c3a50988e0b8004c6626` |
| Validation control | `9dc1c262f20e8ab191133d0b02b063502a53c5d9298d187fe3ec3d74a79f37fd` |
| Development CLI | `716196a7942e0a3c1c3ece664708ddb3ff7d3e0522abfd1ffe527095b430cce8` |
| VmHWM fixture | `406fd57b1d6d9842a2a9ae878b32336255d933e7d789344478d58b0abd58f8d0` |
| Fault boundary | `dd24af6f57dedbd06f54c6cee3e0a8d9d5960085561595b5281f04e0891087ae` |
| Blood 0.0.29 executable, 60aab0c7 | `af9a8d3ac8331cc3ce1c3e454826ede42ab27539c3baebf6e147a03fb2c06c69` |
| Local replay utility | `0d5c6788b9e87eb2f6672ae7dd1fb1fc9e4d13b930d988f28e4c040ff5b79c19` |
| Local functional run `build/heap-smoke-110ee857-f495-4834-865e-9c41aa45c621.json` | `8a77a9634bec79aa55cfd525758943562fdb5e5bc25e372b3525cefba701bf8b` |
| Local measured run `build/heap-grid-4c9d67c1-671a-43ae-b567-bf9987da8dc5.json` | `1d775d93d3f76671e88f8e45443472cb159ed032bf9566c64e246d5b579ca6dc` |

### Costs by site

* The reader at [`program_file`](../../../src/samples.blood) on line 24 allocated one snapshot per file. The runtime reported 2291 byte-buffer allocations across the 26 files for each method, exactly one per complete or partial chunk. On case 26 they totaled 7681880 bytes. Reusing a 32776-byte block could save 234 allocations and 7649104 cumulative bytes there. This would leave roughly the same simultaneously live memory if only one block is live at a time. Test this separately before suggesting a change.
* [`accumulate` and `stereo_energy`](../../../src/analysis.blood) on lines 21 and 32 had zero attributed allocations. The profiler recorded no counted buffer copies and no allocations still live at exit in either method. Decoding every sample into the snapshot still writes the entire payload. These counters cannot exclude compiler inlining or work outside the tracked runtime.
* The argument and signal sites accounted for two allocations of 304 bytes total and three of 408 bytes total, respectively. One other allocation used 32 bytes. These counts were identical for every method and case. [Summary construction and encoding](../../../src/analysis.blood) starting on line 115 accounted for three extra allocations totaling 1278–1490 bytes on the analyzer. The largest increase in simultaneously live heap was 750 bytes on the two-frame silence. All other peak live counts in bytes matched the control.
* The analyzer used higher median paired process CPU on all 26 inputs. The 960000-frame 24-bit case cost an additional 24.7215 ms at the paired median. Across the instrumented comparison the highest observed VmHWM was 10080 KiB for validation and 10548 KiB for analysis. These include code, loader and runtime differences. They do not estimate an individual heap block.

### Reading the tables

Each allocation pair gives validation / analysis. Snapshot and byte-buffer columns match between arms. Pattern names use the [stereo grid definitions](analysis-grid.md). Counts include any allocator capacity and guards measured by the runtime.

Each timing comparison had 278,944,980 measured input frames per arm, excluding the two warm-up pairs per case. The same physical file, path, bytes and command are used for the observer comparison. Only the observation environment and profile activity differ. Report medians in ms, CPU median absolute deviation, the ordered paired interval above, nearest-rank elapsed p95, maximum elapsed and maximum measured peak KiB. Leave the host unchanged. Warm-ups do not establish cache residency.

The measured comparison ran 09:10:09–09:11:03 UTC under Linux 7.0.0-56-generic on an Intel i9-9900K with 16 available logical CPUs, generic Clang 19.1.1, ALSA 1.2.11, powersave governor and balance_performance preference. The one-minute load changed from 14.68 to 15.24. The clock was monotonic with reported 1 ns resolution. CPU, address space and data limits were unlimited. The stack soft limit was 8 MiB and the descriptor soft limit was 4096. Cgroup CPU and memory ceilings were unavailable. Do not use the reported process tails as real-time bounds.

### Heap observations

| Case | Hz | Bits | Pattern | Frames | Buffers | Buffer bytes | Snapshot bytes | Allocations | Cumulative bytes | Peak live bytes |
| ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 48000 | 16 | silence | 2 | 1 | 72 | 32 | 8 / 11 | 848 / 2126 | 472 / 1222 |
| 2 | 96000 | 32 | energy | 960000 | 235 | 7681880 | 7680008 | 242 / 245 | 15362632 / 15364101 | 7713120 / 7713120 |
| 3 | 44100 | 16 | tail | 4097 | 2 | 16464 | 16396 | 9 / 12 | 33604 / 35074 | 33124 / 33124 |
| 4 | 44100 | 16 | maximum | 441000 | 108 | 1764864 | 1764008 | 115 / 118 | 3529616 / 3531097 | 1780736 / 1780736 |
| 5 | 44100 | 24 | tail | 4097 | 2 | 32848 | 32784 | 9 / 12 | 66376 / 67853 | 65896 / 65896 |
| 6 | 44100 | 24 | maximum | 441000 | 108 | 3528864 | 3528008 | 115 / 118 | 7057616 / 7059106 | 3561120 / 3561120 |
| 7 | 44100 | 32 | tail | 4097 | 2 | 32848 | 32784 | 9 / 12 | 66376 / 67855 | 65896 / 65896 |
| 8 | 44100 | 32 | maximum | 441000 | 108 | 3528864 | 3528008 | 115 / 118 | 7057616 / 7059104 | 3561120 / 3561120 |
| 9 | 48000 | 16 | tail | 4097 | 2 | 16464 | 16396 | 9 / 12 | 33604 / 35074 | 33124 / 33124 |
| 10 | 48000 | 16 | maximum | 480000 | 118 | 1920944 | 1920008 | 125 / 128 | 3841696 / 3843177 | 1936736 / 1936736 |
| 11 | 48000 | 24 | tail | 4097 | 2 | 32848 | 32784 | 9 / 12 | 66376 / 67853 | 65896 / 65896 |
| 12 | 48000 | 24 | maximum | 480000 | 118 | 3840944 | 3840008 | 125 / 128 | 7681696 / 7683185 | 3873120 / 3873120 |
| 13 | 48000 | 32 | tail | 4097 | 2 | 32848 | 32784 | 9 / 12 | 66376 / 67855 | 65896 / 65896 |
| 14 | 48000 | 32 | maximum | 480000 | 118 | 3840944 | 3840008 | 125 / 128 | 7681696 / 7683184 | 3873120 / 3873120 |
| 15 | 88200 | 16 | tail | 4097 | 2 | 16464 | 16396 | 9 / 12 | 33604 / 35074 | 33124 / 33124 |
| 16 | 88200 | 16 | maximum | 882000 | 216 | 3529728 | 3528008 | 223 / 226 | 7058480 / 7059960 | 3544736 / 3544736 |
| 17 | 88200 | 24 | tail | 4097 | 2 | 32848 | 32784 | 9 / 12 | 66376 / 67853 | 65896 / 65896 |
| 18 | 88200 | 24 | maximum | 882000 | 216 | 7057728 | 7056008 | 223 / 226 | 14114480 / 14115968 | 7089120 / 7089120 |
| 19 | 88200 | 32 | tail | 4097 | 2 | 32848 | 32784 | 9 / 12 | 66376 / 67855 | 65896 / 65896 |
| 20 | 88200 | 32 | maximum | 882000 | 216 | 7057728 | 7056008 | 223 / 226 | 14114480 / 14115968 | 7089120 / 7089120 |
| 21 | 96000 | 16 | tail | 4097 | 2 | 16464 | 16396 | 9 / 12 | 33604 / 35074 | 33124 / 33124 |
| 22 | 96000 | 16 | maximum | 960000 | 235 | 3841880 | 3840008 | 242 / 245 | 7682632 / 7684112 | 3856736 / 3856736 |
| 23 | 96000 | 24 | tail | 4097 | 2 | 32848 | 32784 | 9 / 12 | 66376 / 67853 | 65896 / 65896 |
| 24 | 96000 | 24 | maximum | 960000 | 235 | 7681880 | 7680008 | 242 / 245 | 15362632 / 15364119 | 7713120 / 7713120 |
| 25 | 96000 | 32 | tail | 4097 | 2 | 32848 | 32784 | 9 / 12 | 66376 / 67855 | 65896 / 65896 |
| 26 | 96000 | 32 | maximum | 960000 | 235 | 7681880 | 7680008 | 242 / 245 | 15362632 / 15364120 | 7713120 / 7713120 |

### Validation and analysis

Values are validation / analysis with the same observer. Across 780 measured pairs the two arms together recorded 1102327 minor and 1 major faults, 1635 voluntary and 3246 involuntary context switches.

| Case | CPU | Δ CPU (interval) | CPU MAD | Elapsed | p95 | Maximum | Peak KiB |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 0.8880 / 0.9790 | +0.0805 (+0.0560 to +0.0950) | 0.0420 / 0.0675 | 1.0237 / 1.1257 | 1.2295 / 1.2855 | 1.2346 / 1.3523 | 2548 / 3012 |
| 2 | 11.0320 / 25.6610 | +14.7360 (+14.0600 to +16.2340) | 0.8040 / 1.2690 | 11.6267 / 25.8753 | 14.5283 / 38.7790 | 33.2836 / 49.9632 | 10080 / 10548 |
| 3 | 1.6945 / 1.8700 | +0.1410 (+0.1180 to +0.1820) | 0.0790 / 0.1150 | 3.3225 / 3.4862 | 5.4054 / 5.6023 | 7.2886 / 9.0133 | 2580 / 3044 |
| 4 | 6.6070 / 10.6300 | +4.0850 (+3.7990 to +4.2590) | 0.2230 / 0.4215 | 8.0816 / 12.6681 | 10.8747 / 18.0644 | 17.2395 / 19.1573 | 4288 / 4756 |
| 5 | 1.5985 / 1.7775 | +0.1980 (+0.1360 to +0.2660) | 0.0745 / 0.0370 | 1.8646 / 2.0736 | 3.1075 / 3.2330 | 3.1352 / 3.2845 | 2612 / 3072 |
| 6 | 5.6960 / 13.3565 | +7.4230 (+7.0570 to +7.9140) | 0.3320 / 0.8365 | 5.9389 / 13.7483 | 33.2949 / 23.5540 | 34.4257 / 41.6052 | 6024 / 6484 |
| 7 | 0.9635 / 1.1245 | +0.1380 (+0.1120 to +0.1840) | 0.0615 / 0.0565 | 1.1273 / 1.2927 | 1.3649 / 1.5789 | 1.4872 / 1.8727 | 2612 / 3076 |
| 8 | 5.3435 / 12.0065 | +6.6855 (+6.4770 to +6.9170) | 0.1250 / 0.1815 | 5.5423 / 12.2024 | 6.7786 / 14.4130 | 7.4663 / 18.8262 | 6024 / 6492 |
| 9 | 0.9485 / 1.0390 | +0.1050 (+0.0730 to +0.1380) | 0.0495 / 0.0590 | 1.1125 / 1.2048 | 1.2606 / 1.4080 | 1.3237 / 1.4733 | 2580 / 3032 |
| 10 | 4.0890 / 6.5785 | +2.4515 (+2.3890 to +2.6370) | 0.1590 / 0.2025 | 4.2987 / 6.8265 | 7.4900 / 12.3409 | 7.5849 / 12.6349 | 4440 / 4908 |
| 11 | 0.8235 / 0.9535 | +0.1350 (+0.1110 to +0.1480) | 0.0380 / 0.0375 | 0.9681 / 1.1093 | 1.1365 / 1.2811 | 1.1496 / 1.4896 | 2612 / 3068 |
| 12 | 5.8055 / 13.5570 | +7.8230 (+7.4950 to +8.7170) | 0.2040 / 0.4285 | 10.7648 / 19.8943 | 49.8825 / 41.7848 | 158.8686 / 81.5537 | 6328 / 6792 |
| 13 | 0.9665 / 1.0860 | +0.1245 (+0.0860 to +0.1590) | 0.0390 / 0.0590 | 1.1281 / 1.2537 | 1.3166 / 1.4692 | 1.3451 / 1.5402 | 2612 / 3076 |
| 14 | 8.1840 / 20.0705 | +11.5900 (+8.8080 to +12.2020) | 0.5960 / 1.1330 | 8.6465 / 20.5189 | 12.3109 / 24.4088 | 12.6367 / 24.9996 | 6328 / 6788 |
| 15 | 1.2675 / 1.4325 | +0.1415 (+0.0340 to +0.2040) | 0.1615 / 0.1380 | 1.5424 / 1.6291 | 3.9155 / 3.0456 | 4.4789 / 5.6528 | 2580 / 3048 |
| 16 | 7.7545 / 12.9910 | +5.5100 (+4.9940 to +6.9580) | 0.6270 / 0.9620 | 8.9246 / 13.4209 | 14.1599 / 20.5279 | 14.7289 / 53.5326 | 6008 / 6464 |
| 17 | 1.4895 / 1.7100 | +0.2070 (+0.1710 to +0.2740) | 0.0980 / 0.1040 | 2.7535 / 2.8513 | 4.1214 / 3.4113 | 4.7185 / 4.9914 | 2612 / 3072 |
| 18 | 14.0345 / 36.4685 | +22.1460 (+21.1460 to +22.5670) | 0.9335 / 0.7965 | 14.4789 / 36.8786 | 18.1146 / 41.9817 | 21.1414 / 44.6369 | 9472 / 9932 |
| 19 | 1.3410 / 1.5630 | +0.2030 (+0.1300 to +0.2830) | 0.0990 / 0.0740 | 1.5855 / 1.7851 | 2.6313 / 5.0298 | 4.4870 / 9.2563 | 2612 / 3072 |
| 20 | 14.0060 / 35.4785 | +21.5495 (+20.3460 to +21.9420) | 0.4945 / 0.6675 | 14.2907 / 35.8433 | 15.8326 / 37.8011 | 17.0774 / 38.3022 | 9472 / 9932 |
| 21 | 1.5385 / 1.6770 | +0.1645 (+0.0650 to +0.2080) | 0.0735 / 0.0570 | 1.8205 / 1.9294 | 2.8218 / 2.9778 | 2.8424 / 2.9924 | 2580 / 3036 |
| 22 | 12.0025 / 20.9320 | +9.0230 (+8.4330 to +9.7760) | 0.7300 / 1.3530 | 14.0128 / 24.5001 | 29.7086 / 49.8695 | 39.2062 / 51.9029 | 6312 / 6780 |
| 23 | 1.0290 / 1.1230 | +0.1430 (+0.1020 to +0.1840) | 0.2120 / 0.1620 | 1.3842 / 1.8496 | 10.9623 / 9.8388 | 13.5703 / 11.1744 | 2612 / 3076 |
| 24 | 15.5695 / 40.1845 | +24.7215 (+23.2550 to +25.1910) | 0.4485 / 1.5065 | 17.4258 / 43.3752 | 22.6996 / 68.7057 | 28.3532 / 79.2810 | 10080 / 10540 |
| 25 | 1.0690 / 1.2640 | +0.1405 (+0.1260 to +0.1830) | 0.2025 / 0.2390 | 1.4264 / 1.4220 | 3.0250 / 2.8898 | 3.3816 / 2.9712 | 2612 / 3072 |
| 26 | 11.3255 / 27.2075 | +16.1250 (+15.3810 to +24.1190) | 0.6805 / 1.5375 | 11.6072 / 27.7764 | 15.9920 / 42.8095 | 18.9872 / 45.5333 | 10080 / 10544 |

### Cost of observing memory

Values are plain CLI / observed CLI. The maximum VmHWM is available for the observed arm only. The last column flags the upper or lower CPU interval end outside ±max(5% of median control CPU, 0.05 ms), or an absolute elapsed p95 change above max(10% of control p95, 0.30 ms). Across 780 measured pairs the two arms together recorded 1102004 minor and 0 major faults, 1563 voluntary and 4850 involuntary context switches.

| Case | CPU | Δ CPU (interval) | CPU MAD | Elapsed | p95 | Maximum | Observed KiB | Outside |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | 0.7575 / 0.9205 | +0.1815 (+0.1480 to +0.1880) | 0.0275 / 0.0295 | 0.8838 / 1.0715 | 0.9660 / 1.2650 | 1.2023 / 1.2720 | 3012 | CPU |
| 2 | 38.7445 / 39.0310 | -0.2000 (-0.5580 to +1.0980) | 0.8745 / 0.8230 | 44.6109 / 43.4730 | 57.4147 / 81.2457 | 60.0281 / 85.8962 | 10540 | p95 |
| 3 | 1.4040 / 1.7360 | +0.3000 (+0.2500 to +0.3270) | 0.0690 / 0.0480 | 2.6907 / 3.1312 | 3.1510 / 5.0206 | 3.2720 / 5.8525 | 3048 | CPU, p95 |
| 4 | 9.2570 / 9.6620 | +0.2990 (+0.1350 to +1.0070) | 0.9320 / 1.0645 | 9.6313 / 10.2216 | 14.9203 / 14.3455 | 19.4270 / 15.0240 | 4740 | CPU |
| 5 | 1.0815 / 1.2660 | +0.1690 (+0.1530 to +0.2560) | 0.0595 / 0.0610 | 1.2737 / 1.4394 | 2.6523 / 2.5706 | 2.9075 / 3.1807 | 3068 | CPU |
| 6 | 12.1810 / 12.6375 | +0.1710 (-0.0480 to +0.5590) | 0.4565 / 0.5620 | 12.3870 / 12.8675 | 14.8207 / 15.4029 | 15.6128 / 16.0709 | 6488 | none |
| 7 | 0.9185 / 1.0470 | +0.1440 (+0.1150 to +0.1720) | 0.0910 / 0.0650 | 1.0610 / 1.2036 | 1.3283 / 1.6627 | 1.3563 / 2.1603 | 3080 | CPU, p95 |
| 8 | 11.7570 / 12.0215 | +0.2445 (+0.1100 to +0.3270) | 0.1970 / 0.2280 | 11.9398 / 12.2049 | 14.2929 / 12.8315 | 15.4201 / 12.8806 | 6476 | p95 |
| 9 | 0.8825 / 1.0660 | +0.1795 (+0.1540 to +0.2060) | 0.0480 / 0.0580 | 1.0581 / 1.2406 | 1.2224 / 1.4061 | 1.2388 / 1.4514 | 3044 | CPU |
| 10 | 6.3490 / 6.5715 | +0.2220 (+0.1220 to +0.2670) | 0.0610 / 0.0795 | 6.5272 / 6.7691 | 6.8983 / 7.0483 | 7.1530 / 7.9831 | 4900 | none |
| 11 | 0.7905 / 0.9110 | +0.1365 (+0.1200 to +0.1460) | 0.0325 / 0.0345 | 0.9213 / 1.0596 | 0.9872 / 1.8171 | 1.0097 / 2.9163 | 3072 | CPU, p95 |
| 12 | 13.1920 / 13.4065 | +0.2715 (+0.0880 to +0.5640) | 0.2560 / 0.3110 | 13.3768 / 13.5733 | 14.3658 / 19.0924 | 19.1225 / 19.9698 | 6792 | p95 |
| 13 | 0.8840 / 1.0400 | +0.1395 (+0.1200 to +0.1850) | 0.0495 / 0.0540 | 1.0427 / 1.2002 | 1.1739 / 1.4581 | 1.1830 / 1.7868 | 3076 | CPU |
| 14 | 20.1610 / 20.1415 | +0.2645 (-0.2520 to +0.4480) | 0.8265 / 1.0055 | 20.8612 / 20.6397 | 23.6022 / 23.7234 | 24.8332 / 24.2410 | 6796 | none |
| 15 | 1.1080 / 1.3540 | +0.2575 (+0.2050 to +0.3310) | 0.1250 / 0.0995 | 1.3102 / 1.5652 | 1.8054 / 3.2469 | 2.1592 / 3.3904 | 3040 | CPU, p95 |
| 16 | 18.8105 / 19.1715 | +0.1985 (-0.1850 to +0.5460) | 0.3495 / 0.3620 | 19.6320 / 19.6741 | 24.9254 / 23.8082 | 28.2844 / 25.1463 | 6464 | none |
| 17 | 1.3515 / 1.6320 | +0.2705 (+0.2020 to +0.3300) | 0.1065 / 0.0710 | 2.5294 / 1.9803 | 3.1229 / 3.2498 | 3.3056 / 3.7337 | 3076 | CPU |
| 18 | 29.8570 / 29.1885 | +0.0545 (-2.1960 to +0.6640) | 6.0780 / 4.9320 | 30.9031 / 29.4040 | 38.5806 / 40.3138 | 39.6432 / 41.9869 | 9936 | CPU |
| 19 | 1.0605 / 1.2395 | +0.2125 (+0.1430 to +0.2770) | 0.1375 / 0.1465 | 1.2336 / 1.4276 | 1.4895 / 1.8641 | 1.4944 / 2.3503 | 3072 | CPU, p95 |
| 20 | 27.3795 / 25.7945 | -0.0200 (-0.9680 to +0.5040) | 4.0590 / 2.2025 | 27.6911 / 26.3740 | 46.1342 / 38.6046 | 46.5690 / 47.9665 | 9936 | p95 |
| 21 | 1.2645 / 1.5310 | +0.2400 (+0.2090 to +0.2880) | 0.1145 / 0.1580 | 1.4791 / 1.8332 | 2.8175 / 3.0884 | 4.8494 / 3.1174 | 3076 | CPU |
| 22 | 20.7125 / 21.2880 | +0.4720 (-0.2580 to +0.8840) | 0.5645 / 0.6410 | 25.2465 / 28.5961 | 60.2539 / 68.2431 | 74.1240 / 79.6637 | 6788 | p95 |
| 23 | 0.8995 / 1.0105 | +0.1745 (+0.1350 to +0.2490) | 0.1540 / 0.1090 | 1.0787 / 1.2268 | 7.5229 / 10.5881 | 8.1548 / 10.6682 | 3060 | CPU, p95 |
| 24 | 38.2125 / 37.4630 | -0.3800 (-1.5260 to +1.8120) | 2.7585 / 2.2795 | 41.5027 / 40.2767 | 51.5299 / 61.4602 | 55.5042 / 127.0372 | 10536 | p95 |
| 25 | 1.1445 / 1.3545 | +0.2050 (+0.1640 to +0.2340) | 0.1205 / 0.0855 | 1.7000 / 1.8412 | 3.3873 / 3.4413 | 9.3976 / 3.4823 | 3068 | CPU |
| 26 | 38.7775 / 39.0835 | +0.0495 (-0.2400 to +0.6000) | 1.0985 / 0.9135 | 39.9411 / 39.9655 | 44.8806 / 45.0108 | 56.1100 / 66.4339 | 10564 | none |

The observer comparison crossed at least one limit in 21 cases, with 15 CPU and 12 p95 flags. Its median paired CPU was positive in 23 cases. In case 1 the median difference was +0.1815 ms with an interval from +0.1480 to +0.1880 ms. In case 26 it was +0.0495 ms with an interval from −0.2400 to +0.6000 ms. This includes variation in launch, dynamic loading, memory reporting and scheduling. Apply equal instrumentation within a comparison. Retain both timings and avoid a fixed subtraction.

## Reproduction

Use the [ordinary isolated account](../progress.md#inputs-and-offline-verification). Run in the checkout. Leave the working build and every earlier raw result intact. The last command prints a generated JSON report. The profiler is used only in the separate accounting phase, with the same Blood release as the build. Keep the tools and environment fixed. A new build needs its own measurement.

```sh
BLOOD_JOBS=2 make build/ae7 build/pcm.so build/analysis_io.so
BLOOD_JOBS=2 python3 -B tests/analysis_cost.py --test
BLOOD_JOBS=2 python3 -B tests/analysis_memory.py --runs 30
```
