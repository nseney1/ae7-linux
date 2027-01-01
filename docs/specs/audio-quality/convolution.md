# Full finite convolution on generated stereo files

## Scope and gates

**2027-01-01 UTC, Q08 and Q15.** First measure the whole direct convolution of the two channels. The [earlier scalar experiment](../../../tests/filter.blood.in) has a single five-tap example and 65 frames. Check a last input impulse in the first short final block of a longer response before writing new code. Use the [same static-filter requirements](algorithms.md#static-eq-and-convolution). This is a disposable numerical trial. No external impulse response, preset, hardware, stored rendering, playback, export or change to the installed command.

The [RWTH record](https://publications.rwth-aachen.de/record/466561) and [publisher](https://www.logos-verlag.de/cgi-bin/buch/isbn/3943) identify Frank Wefers' 2014 dissertation published by Logos in 2015, ISBN 978-3-8325-3943-6. Chapter 3 of the [book](https://publications.rwth-aachen.de/record/466561/files/466561.pdf) distinguishes splitting the input into blocks from partitioning the response. No relevant erratum appeared in either record on this date. The book reserves rights. Use the mathematical decomposition alone. No text, figures, timing results, software or license terms are imported. The present question concerns the complete finite result on one host. It cannot qualify a streaming algorithm.

## Independent outcome

Use synthetic stereo `source` in signed 16-bit integers at one of the four file rates. Require a separate generated `oracle` of N signed 32-bit stereo frames and, for M > 1, a `tail` with M−1 such frames. Give the temporary program `METHOD RATE N M BLOCK` only. Use canonical integers, 1 ≤ M ≤ 2049 odd, power-of-two block B from 8 through 2048, `1 ≤ N ≤ 10 × rate` and up to 2048 additional reference frames. Allow at most 984960000 real products across the two channels of the reference. Apply the same input, cancellation and work limits to all methods. Keep the raw input and expected result unchanged. Never emit traces. A failed comparison, missing or malformed source, over-budget request, interruption or failed output must not report success.

For tap j from zero, D = (M−1)/2. Use +1 for an even number of set bits in the nonnegative distance from D and −1 for odd. Divide by P, the smallest power of two at least M. These original test taps have L1 norm M/P. Thus the input peak times M/P bounds the entire causal output. Symmetry gives D frames of group delay away from nulls. The nonzero endpoint taps make the full M−1 sample tail observable. No alignment crop is allowed. Use a separate zero start for each channel.

Convolve the raw integer sequences independently in Python with the unscaled signed taps. Each exact sum fits a signed 32-bit integer since `32768 × 2049 < 2³¹`. Divide by `32768 × P` only for comparison. The direct binary64 sum of these dyadic values should be exact. Require equality for every sample. Check the peak, energy, tail, bound, first and last samples and maximum error separately per channel in a bounded aggregate. Deliberately break the last tail word, each channel, different interior blocks and a low bit. Check an aligned full-scale transient, step, Nyquist, silence, independent noise, block boundaries, partial blocks, M greater than N and the ten-second limit. Exercise delay and instantaneous complex phase away from zero response. `validate` reads the same files without applying a filter or making a comparison claim.

**Length correction before implementation.** An initial draft limited the complete result to ten seconds, using the export rule. The [render plan](design.md#render-plan) explicitly requires the test-only full 960512-frame reference for N = 960000 and M = 513. Reserve the body and tail independently under the existing file reader's limits and cover that exact case. The work limit above is the stereo product count for this example. A live or export request still cannot emit the extra frames.

## When to compare transforms

Measure two warm-up pairs followed by 30 alternating pairs per case on the ordinary isolated account. Include a minimal input and a 96000 Hz maximum extent. Compare 24579 frames at tap counts 5, 17, 33, 65, 129, 257, 513, 1025 and 2049 at 48000 Hz with B = max(8, M−1). Charge both channels, process startup, reading source and reference, checking the entire output, summary and teardown. Exclude generation of the files and the independent comparison of the report. Keep raw observations and failed cases. Do not run a project suite at the same time.

Before implementing a transform alternative, require measured evidence of a plausible crossover. For each 24579-frame workload compare the observed direct minus validation median paired CPU to a work estimate from the [file band study](file-spectrum.md). Use the same generic radix-2 transform length K, the least power of two at least B+M−1. Divide that study's 49159-frame radix-2 whole-process median CPU by its complete window count, then multiply by `1 + 4 × ceil(N/B)` for one kernel transform and a forward and inverse on each block of each side. Require a case where direct work costs more than this estimate and one where it costs less. This is a screen for experimentation, not a performance prediction. The estimate includes unrelated work and omits products and overlap summation.

Only after this screen, compare an unpartitioned response with zero-padded overlap-add on exactly the same workloads. Accumulate each block at its input offset through its own final valid tail. Include all transform setup and inversion. Require absolute error ≤ 10⁻¹¹ FS for every output sample, including the imaginary residual after inverse normalization, and no altered guard or cancellation result. Compare the same paired CPU, p95 elapsed and maximum memory criteria as the [band experiment](file-spectrum.md#method-and-comparisons) separately per workload. Report block fill as well as filter group delay. Always retain the direct implementation. A single favorable workload cannot select a new default.

## Direct results on 2027-01-01 UTC

The first two [subprocess tests](../../../tests/convolution.py) returned 1 and `invalid trial` on the older five-tap fixture. The [new reference](../../../tests/convolution.blood.in) retained 193 frames for a 65-frame input and 129 taps. For 960000 frames and 513 taps it compared all 960512 stereo frames exactly, including the final low-level opposite channel. An additional 44 rate and size comparisons covered 39196 stereo frames with zero maximum error. The response to an impulse verifies the same taps used for the independent complex group-delay calculation. A reversed sign pattern at 32767 counts reached the predicted bound. This is a finite digital check. It cannot qualify a headphone correction.

The program refused 18 isolated one-count changes across the body and tail. A full output sink failed. Interruption at read, before emission and on the 41st cancellation check also prevented success. The last check occurs during a longer computation, after input. The [cost test](../../../tests/convolution_cost.py) first failed on the missing script, then checked both validation and convolution. The generated cost files use separate 257-word sequences at each side, seed 8271, with a final incomplete repetition. For speed outside timing, scatter one period and the final remainder in Python and sum shifted exact contributions. Direct Blood sums each full output in increasing tap order. Check aggregate energy within `10⁻¹⁰ × max(1, exact energy)` in binary64 as the sum of integer squares can exceed 53 bits. Require exact output samples regardless. For 960000 input frames the timed workload has 65 taps. Keep the separate 513-tap correctness check above.

Use `7e9afea482d684bf071bbd7727191aaf4816fd55` with the signed range, spectrum and direct filter tests present. The [input digest](../progress.md#inputs-and-offline-verification) was `3dadd1be6a763ec10ff198f4a22dd4e18b1fc17bbf9edb96ea800556ee62fb0c`. Both arms used the same disposable executable, SHA-256 `75e1231528913121bec77efdaf8cd220b3d88784ca3b1c417c469c1291d8231c`, with the process and interrupt boundaries of the [band study](file-spectrum.md#results-on-2027-01-01-utc). The [measurement conditions and table conventions](file-spectrum.md#results-on-2027-01-01-utc) apply, with 44 interruption checks before the timed pairs. No concurrent project suite.

### Validate and direct

**08:18:19–08:18:36 UTC.** 330 measured pairs. 35,436,360 input frames per arm. One-minute host load 3.90 → 3.84. Both arms together recorded 414704 minor and 0 major faults, 660 voluntary and 223 involuntary switches. Values below are validate / direct. Retained local report `build/fir-direct-71ab7efd-d478-46bc-931a-82d0fdd3cfaa.json`, SHA-256 `632923e06802d8b4291fd6c8dc616543996344d5f2e171f7b5e76b1c43352a3a`.

| Case | Frames | CPU | Δ CPU (interval) | CPU MAD | Elapsed | p95 | Maximum | Max KiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| one | 1 | 0.7255 / 0.7285 | +0.0055 (-0.0160 to +0.0220) | 0.0130 / 0.0105 | 0.8399 / 0.8482 | 0.8676 / 0.8925 | 0.8736 / 0.8967 | 2588 / 2592 |
| m5 | 24579 | 1.1795 / 2.0570 | +0.8815 (+0.8580 to +0.9040) | 0.0400 / 0.0515 | 1.3113 / 2.2030 | 1.4276 / 2.3352 | 1.4687 / 2.3362 | 2908 / 3260 |
| m17 | 24579 | 1.1490 / 2.6450 | +1.5180 (+1.4910 to +1.5440) | 0.0450 / 0.0530 | 1.3011 / 2.7940 | 1.4304 / 3.0170 | 1.5069 / 3.1325 | 2904 / 3256 |
| m33 | 24579 | 1.3190 / 3.8850 | +2.5215 (+2.4700 to +2.5640) | 0.0705 / 0.1175 | 1.4893 / 4.0904 | 1.9221 / 4.8136 | 1.9462 / 4.8882 | 2904 / 3256 |
| m65 | 24579 | 1.2240 / 5.3550 | +4.1500 (+4.1060 to +4.1680) | 0.0425 / 0.0615 | 1.3552 / 5.5258 | 1.4503 / 5.7131 | 1.5836 / 5.9411 | 2904 / 3260 |
| m129 | 24579 | 1.2165 / 9.0155 | +7.8000 (+7.7670 to +7.8280) | 0.0480 / 0.0750 | 1.3653 / 9.1858 | 1.4420 / 9.3644 | 1.4459 / 9.4807 | 2904 / 3260 |
| m257 | 24579 | 1.2735 / 15.8810 | +14.5820 (+14.5690 to +14.6150) | 0.0465 / 0.0585 | 1.4211 / 16.0498 | 1.5529 / 16.1803 | 1.5881 / 16.7715 | 2904 / 3264 |
| m513 | 24579 | 1.1620 / 29.1420 | +27.9680 (+27.9020 to +28.0230) | 0.0685 / 0.0805 | 1.3007 / 29.2824 | 1.4313 / 29.5004 | 1.4313 / 29.5786 | 2904 / 3272 |
| m1025 | 24579 | 1.2025 / 56.3125 | +55.1275 (+55.0020 to +55.2840) | 0.0550 / 0.1790 | 1.3352 / 56.4982 | 1.4219 / 58.2528 | 1.4314 / 58.4347 | 2904 / 3280 |
| m2049 | 24579 | 1.2185 / 110.5760 | +109.3475 (+109.0320 to +109.6930) | 0.0640 / 0.4355 | 1.3739 / 110.7346 | 1.7186 / 113.4134 | 1.7876 / 114.3471 | 2904 / 3304 |
| long | 960000 | 15.4970 / 174.2460 | +158.5380 (+158.1480 to +158.9880) | 0.2095 / 0.5720 | 15.6872 / 174.4585 | 17.2295 / 175.9119 | 17.9850 / 194.1963 | 13864 / 28836 |

### Work estimate before the transform implementation

The direct column is measured median paired CPU above validation in ms. The estimate uses the corresponding measured window time from the [radix-2 comparison](file-spectrum.md#direct-and-radix2) multiplied by the number of transforms. The last column combines unlike workloads only to decide whether a matched comparison is worth doing.

| Taps | B | K | Transforms | Spectrum windows | Direct ms | Estimate ms |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 5 | 8 | 16 | 12293 | 3072 | +0.8815 | 12.6291 |
| 17 | 16 | 32 | 6149 | 1536 | +1.5180 | 9.8320 |
| 33 | 32 | 64 | 3077 | 768 | +2.5215 | 8.5359 |
| 65 | 64 | 128 | 1541 | 384 | +4.1500 | 8.5096 |
| 129 | 128 | 256 | 773 | 192 | +7.8000 | 8.6781 |
| 257 | 256 | 512 | 389 | 96 | +14.5820 | 9.1172 |
| 513 | 512 | 1024 | 197 | 48 | +27.9680 | 9.4642 |
| 1025 | 1024 | 2048 | 101 | 24 | +55.1275 | 9.8559 |
| 2049 | 2048 | 4096 | 53 | 12 | +109.3475 | 11.3023 |

Five direct differences were below the estimates and four above. This met the predeclared exploration criterion. In particular the comparison switched sides between 129 and 257 taps. Measure both arms independently before deciding which is cheaper.

## Matched overlap-add comparison on 2027-01-01 UTC

The three-block test (`ola 48000 131 257 64`) first returned 1. The [implementation](../../../tests/convolution.blood.in) now transforms the complete zero-padded filter once and uses the [same radix-2 transform](../../../tests/radix2.blood.in) for each padded input block. Complex multiplication, conjugation and division by K give the inverse. Check the imaginary part and the unused suffix before summing each contribution. Keep all valid overlaps even when M exceeds B. This test uses whole arrays and one serial process. It makes no streaming memory or latency guarantee.

* The separate 513-tap trial checked 960512 output frames with both methods. The smaller rate and boundary grid covered 88 stereo comparisons and 78392 output frames across the two methods. Worst absolute sample difference from the independent integer oracle was 1.6653345 × 10⁻¹⁶ FS. Both detected every corrupted answer and honored the interruption and failed-output tests.
* The paired runner first refused `--ola` with exit 2. Its new path uses the same binary for both arms. Each accepts the same files and reports the measured result only after verification. All 11 sets of input and reference hashes matched the first study. The new binary includes both methods. Compare the direct control **within** this second run. Timing differences between runs mix build and host effects.
* Both arms had 35436360 input frames and checked 35560920 output frames each, excluding warm-ups. Overlap-add had maximum sample error 1.1102231 × 10⁻¹⁶ FS and maximum imaginary residual 6.3317407 × 10⁻¹⁷ FS in the paired run. Both are below the predeclared 10⁻¹¹ bound.

Use `e03ba82a82fb43efb28c2aa6da0de7f974102e41` with the spectrum, filter, overlap detector and linked expiry work in progress. The working input digest was `34179d98e4b6d3625a5107f7496b6581a66a21afe5e8bc04477c5da43c6082fa`. Executable SHA-256 `9aaebb7b5f5ddd17738e6e71473aa323a8ebfa5213c9ca7f55d1da66b1f328d5`. Same toolchain and measurement boundaries as above. The process ran on a shared host with background work. No concurrent project suite.

### Direct and ola

**08:43:49–08:44:10 UTC.** 330 measured pairs. 35,436,360 input frames per arm. One-minute host load 13.14 → 12.14. Both arms together recorded 615553 minor and 2 major faults, 676 voluntary and 419 involuntary switches. Values below are direct / ola. Retained local report `build/fir-ola-545cbec8-271f-4095-af7d-7db556f31b2b.json`, SHA-256 `06cd943712cb524a55605f19dbb25758811990c96232b08cee94c444a4654221`.

| Case | Frames | CPU | Δ CPU (interval) | CPU MAD | Elapsed | p95 | Maximum | Max KiB | Missed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| one | 1 | 0.7660 / 0.7770 | +0.0095 (-0.0090 to +0.0260) | 0.0365 / 0.0390 | 0.9161 / 0.9251 | 1.4234 / 1.3905 | 1.4826 / 1.4602 | 2608 / 2608 | CPU |
| m5 | 24579 | 2.1685 / 6.6450 | +4.4570 (+4.3240 to +4.5620) | 0.0735 / 0.1205 | 2.3365 / 6.8216 | 2.7091 / 8.1182 | 3.1768 / 8.1306 | 3276 / 3276 | CPU, p95 |
| m17 | 24579 | 2.6740 / 5.6195 | +2.9510 (+2.8810 to +3.0380) | 0.1120 / 0.1670 | 2.8788 / 5.8373 | 4.4013 / 9.7235 | 4.4369 / 9.8025 | 3272 / 3276 | CPU, p95 |
| m33 | 24579 | 3.1190 / 5.0935 | +1.9860 (+1.9370 to +2.1130) | 0.1185 / 0.1395 | 3.3215 / 5.3104 | 4.8494 / 8.0289 | 4.9827 / 8.6448 | 3276 / 3276 | CPU, p95 |
| m65 | 24579 | 4.2850 / 4.9720 | +0.6800 (+0.5770 to +0.7530) | 0.0710 / 0.0875 | 4.4895 / 5.1753 | 6.4591 / 8.4434 | 6.5558 / 8.7298 | 3276 / 3280 | CPU, p95 |
| m129 | 24579 | 7.4050 / 5.0940 | -2.2740 (-2.3200 to -2.0470) | 0.0725 / 0.1005 | 7.6215 / 5.3114 | 9.9390 / 8.6166 | 9.9651 / 8.9002 | 3280 / 3292 | none |
| m257 | 24579 | 13.1345 / 5.2435 | -7.8525 (-7.9850 to -7.7990) | 0.1205 / 0.0855 | 13.3267 / 5.4310 | 13.8316 / 5.7010 | 15.2886 / 5.7720 | 3280 / 3316 | none |
| m513 | 24579 | 24.3535 / 5.5870 | -18.8035 (-19.1020 to -18.4920) | 0.4630 / 0.1195 | 24.6043 / 5.8271 | 25.6111 / 6.8660 | 26.7229 / 6.8930 | 3288 / 3344 | none |
| m1025 | 24579 | 45.4150 / 5.6265 | -39.8990 (-40.3550 to -39.5320) | 0.6700 / 0.1370 | 45.6009 / 5.8264 | 47.5220 / 6.1758 | 47.9224 / 6.2275 | 3300 / 3408 | none |
| m2049 | 24579 | 89.8425 / 6.4550 | -83.3710 (-84.1460 to -82.7620) | 0.8825 / 0.0800 | 90.0421 / 6.6548 | 92.4930 / 6.8937 | 95.6635 / 7.1018 | 3320 / 3544 | RSS |
| long | 960000 | 126.0625 / 151.9460 | +26.1535 (+23.1860 to +29.5010) | 4.4970 / 3.7365 | 126.3197 / 152.5774 | 195.9130 / 272.1098 | 214.8259 / 378.3071 | 28852 / 28864 | CPU, p95 |

At 24579 frames the median paired CPU difference changed sign between 65 and 129 taps, earlier than the estimate. Only 129, 257, 513 and 1025 taps met all three local criteria. At 2049 taps the maximum process memory increased by 224 KiB despite lower CPU. At 65 taps the ten-second input cost 26.1535 ms extra median paired CPU, with an elapsed p95 of 272.1098 ms versus 195.9130 ms. Timing includes process startup and output. Retain these misses and the direct reference. Do not choose a transform automatically from this run.

For a conventional block implementation, the first frame of each complete block waits for up to B−1 other frames before processing. The filter adds a group delay of (M−1)/2 away from response zeros. These are sample counts, independent of compute time. At 48000 Hz and 129 taps the two counts are 127 and 64 (2.646 and 1.333 ms). At 2049 taps they are 2047 and 1024 (42.646 and 21.333 ms). Actual buffering, scheduling and return delay have no live measurements here.

## Reproduction

Use a generic build on the [isolated account](../progress.md#inputs-and-offline-verification). Keep measurements separate from test suites. The validation comparison above predates the added transform code. A repeat on the combined binary is a new comparison.

```sh
BLOOD_JOBS=2 make build/ae7 build/analysis_io.so build/pcm.so
BLOOD_JOBS=2 python3 -B tests/convolution.py
BLOOD_JOBS=2 python3 -B tests/convolution_cost.py --runs 30
BLOOD_JOBS=2 python3 -B tests/convolution_cost.py --ola --runs 30
```
