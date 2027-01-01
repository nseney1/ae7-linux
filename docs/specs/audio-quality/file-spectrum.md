# One band of a generated file

## Predeclared scope

**2027-01-01 UTC, Q05.** The [small spectrum experiment](meter-comparison.md) accepts named synthetic shapes. It cannot check whether a changed final word of a signed PCM file affects the correct channel and window. Use only generated inputs and a disposable executable. Request one aggregate explicitly. Never report the source path, raw samples, phases, tone names or detailed bins. There is no file output, playback or equalization. Keep the v1 analyzer unchanged.

In the temporary build only, follow the six analysis arguments with `band SLOT LOW HIGH L K HOP METHOD`. The [source](../../../src/samples.blood) retains its four rates, three signed widths, two slots in FL then FR order, carrier exclusions, exact length and ten-second maximum. Require canonical decimal integers, a single FL or FR, 0 ≤ LOW < HIGH ≤ F/2 in whole Hz at input rate F, 16 ≤ L ≤ K ≤ 4096, a power of two K no larger than 4L, ceil(L/4) ≤ HOP ≤ L and at least one full window. Freeze the budget before reading. For direct comparison require no more than 134217728 products of a sample with a complex exponential, counted as windows × L × (1+K/2). Reject over-budget requests. Interrupted or incomplete input, changed identity, an unavailable method, bad geometry and failed output must not claim success.

## Method and comparisons

Begin with `direct`. Divide by the magnitude of the signed negative endpoint, using the aligned width when the reader has shifted 24-bit words. Start at frame zero. Every complete segment uses the L-point periodic Hann with no detrending, followed by K−L zeros. Compute the unnormalized forward transform with negative exponents. At each nonnegative bin, average squared magnitudes over all complete windows. Divide by F times the sum of squared weights and add the negative-frequency partner. DC and Nyquist each have one term. Multiply by F/K to integrate. Report full-band and selected power in squared full-scale units, hop count, ignored tail, window, grid, units and equivalent noise bandwidth. Keep silence in the covered unwindowed data distinct from a nonzero sample at a zero window weight. A silent result says nothing about an ignored partial hop.

Assign bin power uniformly within its own cell, clipped at DC and F/2. In units of F/(2K) the cell is [max(0, 2k−1), min(K, 2k+1)]. Use exact integer overlap in units of 1/(2K) Hz before forming the fraction. An endpoint bin therefore has a half-width cell containing its full single-sided power. Adjacent selections must add back to total power. No logarithm, amplitude estimate or interpolation of missing samples is implied.

Require a relative difference ≤ 10⁻¹⁰ of the full window-weighted time power for both integrated powers, with exact zero when the time power is zero. Compare all 12 width and rate combinations against an independent direct sum with full negative frequencies as well as the weighted time-domain mean. Exercise DC, Nyquist, a phase-offset coherent tone, a half-bin tone, a second tone, seeded noise, sparse impulses, padding, odd L, nonintegral bin edges and a partial hop. Check both polarities, channel isolation, silence and a one-count change. Preserve the first failure and its correction.

Only after the direct result passes, test a serial generic radix-2 transform with the same input and output policy. No external library. Compare also with the direct implementation for every allowed transform length and check a full ten-second input. Compare startup, CPU, elapsed distribution, peak memory, intervention and faults. Use the same generic builds and inputs, two warm-up pairs and 30 alternating measured pairs. Within each workload a candidate needs a negative upper end of the 10th to 21st ordered CPU difference interval, no elapsed p95 increase over the larger of 0.3 ms and 10%, and no peak memory increase above the larger of 128 KiB and 5%. Retain the direct method regardless. Do not infer real-time or other-host behavior from this test.

## Conventions and privacy

On 2027-01-01 UTC the [FFTW 3.3.11 manual](https://www.fftw.org/doc/The-1d-Discrete-Fourier-Transform-_0028DFT_0029.html) defined the forward sign and lack of normalization used here. The [release notes](https://www.fftw.org/release-notes.html) did not identify a change to that convention. The [SciPy 1.18.0 documentation](https://docs.scipy.org/doc/scipy-1.18.0/reference/generated/scipy.signal.welch.html) describes combining the one-sided density and averaging segment estimates. The [1.18.0 changes](https://docs.scipy.org/doc/scipy/release/1.18.0-notes.html) showed no correction under Welch. This trial deliberately disables detrending and uses a fixed explicit hop, padding, complete-window policy and fractional edges. Neither document specifies the trial's band split. The [FFTW software terms](https://www.fftw.org/doc/License-and-Copyright.html) include GPL version 2 or later. The [SciPy source terms](https://github.com/scipy/scipy/blob/v1.18.0/LICENSE.txt) include notice, disclaimer and endorsement conditions. Only mathematical definitions were consulted. No code, tables, assets, library linkage or additional runtime license followed.

The [fixture](../../../tests/file_spectrum.blood.in) uses the existing read-only input and cancellation path. All four rates are checked by the source reader. Calculate the product budget after bounding frames, dimensions and hop. At most 960000 windows times 4096 samples times 2049 bins fits the unsigned count even before rejecting excessive work. Only a fixed-size JSON report of at most 4096 bytes can leave the process. The allocated window, sums, two trigonometric tables and work vectors hold at most `8 × (5K + K/2 + 1)` bytes of binary64 data beyond the input snapshot. That bound excludes the vector headers, the reader's current block, allocator and process. No worker, device, clock source for scheduling, service or output file is part of this path. The builder rejects binaries importing sound functions.

The [serial sum](../../../tests/file_spectrum.blood.in) accumulates real and imaginary terms in input order with precomputed trigonometric values at index `n × k mod K`. The [second method](../../../tests/radix2.blood.in) reorders indices by reversing their bits, then doubles the size of combined subtransforms on every pass. The negative-exponent table, window, checked input and final integration are shared. Reset all padding and imaginary entries before the next window. Only the synthetic [shape trial](../../../tests/spectrum.blood.in) has a separate test of isolated tone amplitude.

## Observed checks

The first [file test](../../../tests/file_spectrum.py) failed on the named-shape executable with status 1 and `invalid experiment`. With the direct sum, a bit on FR at frame 8 of 17 changed only FR. The last FL word at frame 16 was ignored because it could not complete a window. A subsequent missing-source test found a prior fixture in the same directory. Give each test its own clean temporary directory. All 72 direct comparisons then passed. Explicit `radix2` initially returned status 1. With both implementations the 144 comparisons across three widths, four rates, two slots and three geometries passed. The largest absolute error divided by time-domain power was 1.0944197 × 10⁻¹⁵. The [Python oracle](../../../tests/spectrum.py) uses squared sine weights, a full two-sided sum and the time energy. Clip the band cells independently using rational bin coordinates.

Nine sizes from 16 to 4096 on a second seeded sequence gave a maximum discrepancy of 1.6828523 × 10⁻¹⁵ relative to weighted time power. Here each result was compared with time energy for total power and direct summation for the band. At 96000 Hz both methods also matched the single-window oracle repeated for 14999 identical windows. Adjacent partial cells added to unity for negative full-scale DC and to 0.25 for half-scale Nyquist. Tests cover silence, a signal only at a zero weight, stale paths, invalid lengths and signs, raw carrier, cancellation, close, changed identity, full and closed output and an over-budget case. In the last case the short-read probe did not observe its second read at offset three. These tests cannot establish response to every file, unusual filesystem or particular headphone.

The first cost test stopped at the missing script, then both matched comparisons passed for the one-window and 64-point cases. The suite initially omitted the file check. After adding it, all seven tests passed. The CLI, adapter and three preloaded boundaries matched their saved bytes. A separate byte comparison of the symbol-bearing receiver fixture failed. All 55 differences came from the GNU build ID and five embedded temporary directory names. After omitting only the 20-byte ID value and substituting a common name in memory, the two inspection hashes were `8fccaa406d78ed219ab2926d6c812035b2d37e173043ac9831837013d49cbb63`. The raw receiver hashes were `11d6742153914406c3ce45fc70286deafb3178dfc69a3fe9e6241b3499d19a20` and `1ba5a7315e5068618a6a06fe09c9236b16c6df85e6168aea9c6b83365d4a61a9`. All 12 optical checks passed. The symbol-bearing fixture is outside both packages. Preserve exact hashes for the shipping executables and archives.

## Timing design

Use the [whole-process comparison](../../../tests/spectrum_cost.py) with a 16-frame minimum, 49159 frames at each of the nine sizes and 960000 frames at size 128. Select FR of a generated signed 32-bit file at 96000 Hz from 237 to 38003 Hz. Use L = K. Hop K, except K/2 for ten seconds. Each covered window has one weighted impulse of −1 at its centre. The sum of squared Hann weights is 3K/8. Expect power 8/(3K) and band share `2 × (38003 − 237) / 96000` because the impulse density is constant across the clipped cells. Verify these analytically and require every subsequent output line to match its first checked result. The source must stay byte-identical. Confirm interruption during input and on emission for each arm before timing. Include all process setup, guard calls, reads, transform and output. Exclude Python generation and verification. No live endpoint is present.

## Results on 2027-01-01 UTC

Use `7e9afea482d684bf071bbd7727191aaf4816fd55` with the signed reader, file transform and direct convolution trial edits present. The [input digest](../progress.md#inputs-and-offline-verification) stayed `3dadd1be6a763ec10ff198f4a22dd4e18b1fc17bbf9edb96ea800556ee62fb0c`. All 11 source hashes matched across the two runs. There was no concurrent project suite. The largest absolute difference normalized by full power in these impulse checks was 1.282308 × 10⁻¹⁴. Each run had 44 additional interruption checks.

| Program or boundary | SHA-256 |
| --- | --- |
| Validation | `9dc1c262f20e8ab191133d0b02b063502a53c5d9298d187fe3ec3d74a79f37fd` |
| Both transforms | `9779db89a1dfc07a613588c6ed3ff76aa6f16adc9df70df3fa62a8bffd6cef26` |
| Process probe | `406fd57b1d6d9842a2a9ae878b32336255d933e7d789344478d58b0abd58f8d0` |
| Interruptions | `dd24af6f57dedbd06f54c6cee3e0a8d9d5960085561595b5281f04e0891087ae` |

Measure full processes on a shared Intel Core i9-9900K with 16 logical CPUs available, Linux 7.0.0-56-generic, generic Blood 0.0.29 and Clang 19.1.1. The ordinary account had no accessible host sound devices. CPU 0 reported `powersave` and `balance_performance`. No host setting changed. Process CPU, data and address-space resource limits were unlimited. Stack soft limit was 8388608 bytes and the descriptor soft limit was 4096. Cgroup CPU and memory maxima were unavailable here. Use the same preloaded memory and I/O probe in both arms. Record its observed child VmHWM and use monotonic elapsed time and resource differences for user plus system CPU. These first warm-ups are separate observations, with no cold-cache guarantee.

All times below are ms. CPU and elapsed are medians. Δ CPU is the median of paired differences, trial minus control, with the 10th and 21st ordered differences in parentheses. MAD is median absolute deviation from each arm's median. Use nearest-rank elapsed p95 and observed maxima of elapsed and KiB. Totals exclude the two warm-up pairs. Thirty pairs per case cannot estimate rare tails or demonstrate other-host behavior. No pass here predicts a stream deadline.

### Validation and direct

**08:17:01–08:17:31 UTC.** 330 measured pairs. 42,073,410 input frames per arm. One-minute host load 3.99 → 3.77. Both arms together recorded 238965 minor and 0 major faults, 671 voluntary and 314 involuntary switches. Values below are validation / direct. Retained local report `build/file-direct-ca01e5c2-5462-480c-b818-22a77b38b4d8.json`, SHA-256 `3b8fec1b65affdb8d5d9af91145cf0e31a0faebf65f288b9a90855250c7eac99`.

| Case | Frames | CPU | Δ CPU (interval) | CPU MAD | Elapsed | p95 | Maximum | Max KiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| one | 16 | 0.6795 / 0.6975 | +0.0130 (0.0000 to +0.0300) | 0.0155 / 0.0185 | 0.7946 / 0.8021 | 0.8291 / 0.8553 | 0.8885 / 0.8567 | 2544 / 2600 |
| k16 | 49159 | 1.1590 / 5.1000 | +3.9600 (+3.9360 to +3.9750) | 0.0535 / 0.0555 | 1.2848 / 5.2377 | 1.5342 / 7.2960 | 1.5758 / 7.5842 | 2960 / 3012 |
| k32 | 49159 | 1.1945 / 4.8280 | +3.6635 (+3.6280 to +3.6940) | 0.0715 / 0.0570 | 1.3335 / 4.9665 | 1.4440 / 5.2755 | 1.4601 / 5.5507 | 2960 / 3012 |
| k64 | 49159 | 1.2885 / 6.0610 | +4.7435 (+4.7140 to +4.7720) | 0.0820 / 0.0900 | 1.4461 / 6.2191 | 1.6903 / 6.4529 | 1.6941 / 7.2420 | 2960 / 3012 |
| k128 | 49159 | 1.2740 / 9.5460 | +8.2515 (+8.2200 to +8.3180) | 0.0530 / 0.0610 | 1.4298 / 9.7184 | 1.5613 / 10.0458 | 1.5774 / 10.6799 | 2960 / 3012 |
| k256 | 49159 | 1.2045 / 16.9480 | +15.6705 (+15.6320 to +15.8000) | 0.0485 / 0.1500 | 1.3399 / 17.1128 | 1.5616 / 17.4715 | 1.6121 / 17.7372 | 2960 / 3012 |
| k512 | 49159 | 1.3265 / 31.7610 | +30.4300 (+30.3870 to +30.5570) | 0.0610 / 0.1600 | 1.4810 / 31.9392 | 2.1351 / 32.7190 | 2.3574 / 43.4196 | 2960 / 3012 |
| k1024 | 49159 | 1.3360 / 61.7305 | +60.4555 (+60.1680 to +60.8750) | 0.0800 / 0.3770 | 1.5086 / 61.9127 | 1.6860 / 65.0619 | 2.7107 / 81.8929 | 2960 / 3016 |
| k2048 | 49159 | 1.2855 / 121.0665 | +119.7760 (+119.5190 to +120.2250) | 0.0710 / 0.4580 | 1.4361 / 121.2641 | 1.5662 / 124.8230 | 1.5956 / 126.1628 | 2960 / 3052 |
| k4096 | 49159 | 1.3050 / 242.2530 | +240.9815 (+239.8940 to +242.5850) | 0.0540 / 1.5110 | 1.4704 / 243.4274 | 5.7652 / 257.7324 | 20.7895 / 331.7025 | 2960 / 3124 |
| long | 960000 | 9.5780 / 327.9835 | +318.4595 (+316.6350 to +319.4570) | 0.0875 / 2.1220 | 9.7681 / 328.1805 | 10.2084 / 340.2905 | 10.2370 / 355.3888 | 10076 / 10128 |

### Direct and radix2

**08:17:42–08:18:14 UTC.** 330 measured pairs. 42,073,410 input frames per arm. One-minute host load 3.89 → 3.89. Both arms together recorded 241407 minor and 0 major faults, 754 voluntary and 359 involuntary switches. Values below are direct / radix2. Retained local report `build/file-radix-87dfd969-aee1-4188-8347-24093be46485.json`, SHA-256 `f1531032e1f75c7abf86e44ef568cecc6cf6cad28575f7ea54a8fcf540daaec9`.

| Case | Frames | CPU | Δ CPU (interval) | CPU MAD | Elapsed | p95 | Maximum | Max KiB | Missed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| one | 16 | 0.7125 / 0.7060 | -0.0115 (-0.0250 to +0.0040) | 0.0165 / 0.0075 | 0.8259 / 0.8270 | 0.9179 / 0.8874 | 0.9189 / 0.9989 | 2600 / 2600 | CPU |
| k16 | 49159 | 5.2275 / 3.1560 | -2.0615 (-2.0980 to -2.0240) | 0.0460 / 0.0385 | 5.3811 / 3.2973 | 5.6078 / 3.5318 | 5.6661 / 3.5361 | 3012 / 3012 | none |
| k32 | 49159 | 4.8315 / 2.4560 | -2.3865 (-2.4210 to -2.3420) | 0.0765 / 0.0520 | 4.9776 / 2.5812 | 9.1186 / 8.9179 | 34.4455 / 14.5812 | 3012 / 3012 | none |
| k64 | 49159 | 5.8635 / 2.1305 | -3.7005 (-3.7310 to -3.6680) | 0.0625 / 0.0220 | 6.0011 / 2.2722 | 6.1100 / 2.4030 | 6.2567 / 2.8454 | 3012 / 3012 | none |
| k128 | 49159 | 9.4540 / 2.1205 | -7.3115 (-7.3690 to -7.2790) | 0.0715 / 0.0745 | 9.6081 / 2.2560 | 9.8576 / 2.5027 | 9.8791 / 2.6060 | 3012 / 3012 | none |
| k256 | 49159 | 16.9815 / 2.1555 | -14.7640 (-14.8350 to -14.7180) | 0.1450 / 0.0935 | 17.1628 / 2.3207 | 20.3720 / 2.9050 | 28.3277 / 2.9260 | 3012 / 3012 | none |
| k512 | 49159 | 31.8330 / 2.2500 | -29.6225 (-29.7930 to -29.5370) | 0.1575 / 0.0660 | 38.8375 / 6.9527 | 79.1877 / 37.2026 | 79.4286 / 37.2679 | 3012 / 3012 | none |
| k1024 | 49159 | 61.3585 / 2.3060 | -59.0095 (-59.2390 to -58.9790) | 0.2260 / 0.0485 | 66.7260 / 8.7699 | 120.8145 / 30.3759 | 124.9554 / 35.2013 | 3016 / 3024 | none |
| k2048 | 49159 | 121.1005 / 2.3420 | -118.7915 (-119.2020 to -118.3730) | 0.5275 / 0.0765 | 121.5085 / 2.4947 | 130.7901 / 15.3782 | 138.9196 / 26.7751 | 3052 / 3068 | none |
| k4096 | 49159 | 241.1430 / 2.5590 | -238.5455 (-239.5640 to -237.3800) | 1.9915 / 0.0710 | 241.3281 / 2.7066 | 249.9244 / 2.9009 | 262.0369 / 2.9231 | 3124 / 3156 | none |
| long | 960000 | 327.0470 / 42.4035 | -284.6310 (-285.9400 to -284.0080) | 1.4435 / 0.1915 | 327.3776 / 42.5936 | 332.7194 / 43.3943 | 348.5782 / 56.2658 | 10128 / 10128 | none |

The one-window CPU interval included a 0.0040 ms increase. All larger workloads passed the local comparison on this run. The ten-second case saved 284.6310 ms median paired CPU with maximum memory unchanged at 10128 KiB. The largest grid instead used an extra 32 KiB with radix-2, within tolerance. Keep direct summation for comparison. No default has been selected for other window counts, layouts or hosts.

## Repeat

```sh
test ! -e /dev/snd && test "$(id -u)" -ne 0
export BLOOD_JOBS=2
make build/ae7 build/analysis_io.so build/pcm.so
python3 -B tests/spectrum.py
python3 -B tests/file_spectrum.py -v
python3 -B tests/spectrum_cost.py --runs 30
python3 -B tests/spectrum_cost.py --radix2 --runs 30
```

The timed processes use a generated impulse train with a known integral. They do not cover every hop, input distribution or operating condition. Rebuild the same methods and repeat on other CPU classes before drawing a portable cost conclusion.
