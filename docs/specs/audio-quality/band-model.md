# A separate reconstruction model

This test measures how closely a finite calculation can approximate a specified continuous waveform. It also bounds the possible difference from the [ideal zero-extended sinc model](peak-budget.md#independent-continuous-model). Keep the two uncertainties separate. The public `ae7.analysis.v1` summary continues to report sample facts only.

## Conditions fixed before implementation

* Take one of FL and FR independently after the shared file reader has validated the format and size. Divide each signed integer by the magnitude of its negative endpoint. Cover one frame through ten seconds at each of 44100, 48000, 88200 and 96000 Hz with S16_LE, sign-extended S24_IN32_LE and S32_LE. Set the sequence to zero on both sides. No assumed guard band, fade or periodic continuation.
* Use input frames as the time unit with the first sample at zero. Let M be the absolute sample peak and N the frame count. Over all real t, including both tails, enclose the maximum absolute value of F(t) = Σ x[j] h(t−j). Use h(t) = sinc(t) sinc(t/40)⁸ with sinc(t) = sin(πt)/(πt) and sinc(0) = 1.
* Require a **linear interval width at most 0.00050 M** for this model. Silence is exactly zero with no dB or time estimate. Report the signed index of the largest sampled magnitude divided by 128 for its time. This locates a grid sample. No promise of a unique continuous maximum or a time error bound.
* Always expose the separate allowance for ideal sinc. A large allowance or an interval crossing a ceiling leaves that decision unresolved. All trials remain unqualified. No electrical, acoustic, loudness, decoder or limiter claims follow.

A finite sequence can have energy close to Nyquist even if generated from a low-frequency sinusoid. In cycles per input frame, h has the spectrum H of a uniform density on [−½, ½] convolved with eight uniform densities on [−1/80, 1/80]. Thus H has area one, equals one through |f| = 0.4 and vanishes from |f| = 0.6. Its shifts by whole cycles sum to one. The model preserves the sample values and admits images in the transition. It can differ substantially from ideal rectangular reconstruction.

## Reference scope

On 2027-01-01 UTC the [ITU index](https://www.itu.int/rec/R-REC-BS.1770/en) listed [BS.1770-6](https://www.itu.int/rec/R-REC-BS.1770-6-202612-I/en) in force with no later correction listed. Annex 2 starts from single-channel linear PCM at 48 kHz. The sinusoidal under-read argument in its attachment does not supply a bound on arbitrary finite inputs. [EBU Tech 3341](https://tech.ebu.ch/publications/tech3341) v4.0 uses specified test signals and includes ripple and missed peaks in its accuracy checks. This original model has different assumptions. We used no reference recordings or published coefficients. [EBU test set terms](https://tech.ebu.ch/publications/ebu_loudness_test_set) restrict use and distribution. No conformity test was performed.

## Error budget in units of M

For M > 0 divide all terms by M. The following bounds were fixed before implementing the new trial. Use 3.14 < π < 22/7 when checking the numerical inequalities.

1. **Truncation.** In a cell [n,n+1], keep j = n−63 through n+64. For distance d ≥ 64 the omitted kernel has magnitude at most 40⁸/(π⁹d⁹). The integral test on both tails gives T = 2(40/64)⁸(1/64+1/8)/π⁹ < 2.207 × 10⁻⁷. Beyond the extended interval [−64,N−1+64] the whole sum is smaller than one. A sample already reaches one.
2. **Coarse samples.** Take eight phases per input cell. The infinite kernel has unit sum at every phase since H has no support at nonzero integers and H(0) = 1. Normalizing the retained coefficients to unit sum changes a dot product by at most A T/(1−T), where A = 2(1 + Σ₁⁶³ 1/(πd)) < 5.012 bounds their absolute sum before normalization. Phase zero takes the original sample.
3. **Fine samples.** Interpolate each coarse interval at u = 0, 1/16, …, 15/16 using the degree-eleven polynomial through the 12 coarse samples at −5,…,6 relative to its left endpoint. The maximum absolute weight sum over these fractions is 1.6236114501953125. For the exact signal the twelfth derivative has magnitude at most (1.2π)¹² √N. To see this, put X(f) = Σ x[j] exp(−2πifj) / M. Cauchy–Schwarz with weight H bounds the integral of H |X| by the square root of the integral of H |X|². Periodicity of X and the unit sum of integer shifts of H reduce the latter integral to one period. Orthogonality gives Σ |x[j]/M|² ≤ N. Differentiation contributes at most (1.2π)¹² on this support. In the interpolation remainder each symmetric pair of node distances has its largest product at u = ½. The resulting error bound is 980(1.2π/8)¹² ∏₀⁵ (j+½)² / 12! < 6.504 × 10⁻⁶.
4. **Numerics.** Check each actual normalized coefficient and interpolation weight against independent outward-rounded arithmetic on this build. Require absolute error ≤ 10⁻¹² per coefficient. Reserve 10⁻⁸ for each of the two dot products. Even 128 coefficient errors on unit inputs, or 12 on coarse values below six, fit easily. In binary64 round-to-nearest with unit roundoff 2⁻⁵³, each dot uses at most 256 operations. Multiplying 256 × 2⁻⁵³/(1−256 × 2⁻⁵³) by the absolute term sum below ten covers the arithmetic. Integer-to-binary scaling is exact. Any subnormal rounding is negligible against the smallest nonzero M = 2⁻³¹. This allowance depends on the checked tables and arithmetic. A changed build needs its own checks.
5. **Combined nodal error.** E = (T + A T/(1−T) + 10⁻⁸) × 1.6236114501953125 + interpolation remainder + 10⁻⁸ < 8.685 × 10⁻⁶. This covers samples in the tails too, including coarse points used from adjacent cells.
6. **Between fine samples.** Use the same 128 unnormalized terms throughout a cell. For the nearest two terms the second moment of H bounds |h″| by π²(1+8/1600)/3. For the others use the product rule and the bounds π/10 and π²/25 on the first two derivatives of sinc(t/40)⁸. They follow from the first absolute moment and support of the sum of eight uniforms. The resulting curvature bound D = 2[π²(1+8/1600)/3 + Σ₁⁶³ (31π/(25d)+11/(5d²)+2/(πd³))] is below 52.171. Linear interpolation on each width-1/128 interval costs at most D/(8 × 128²). Charge T at the endpoints and T in the interior. The combined upper error E + 2T + D/(8 × 128²) is below 0.000408.

For the largest computed magnitude P, report [max(M,P−0.000016 M), P+0.00048 M]. The outward slack covers endpoint arithmetic. Its nominal width is at most 0.000496 M. Validate this choice against a separate adaptive interval reference before using it for comparisons.

## A different bound for ideal sinc

The ideal rectangular spectrum differs only in the two transition strips and their images. Fold the images into one period. For 0.4 < |f| ≤ 0.5 the sum of the absolute spectral differences is 2(1−H(f)) ≤ 1, since H is symmetric and at least ½ there. Thus at any time the difference in the waveforms, and hence between their absolute maxima, is bounded by the integral of M |X| over those strips.

An eighth backward difference multiplies the spectral magnitude by (2|sin πf|)⁸. On the strips this exceeds 1.9⁸. By Cauchy–Schwarz and orthogonality, a conservative allowance is 0.45 ‖Δ⁸x‖₂ / 1.9⁸ since √0.2 < 0.45. Include the first through last differences of the zero-extended input, including eight steps after the final frame. Keep this separate from the numerical interval. The allowance can exceed full scale and grow with input length. It is a sufficient bound only, and can be much larger than the true difference.

## Cost comparison and decision rule

Keep a serial reference. First measure the cost relative to the same validation and cancellation path without reconstruction. Only then compare a test-only variant against the complete serial calculation. All trials use the same signed input, clocks, phase tables, channel order, zero extension and guard checks. No release or hardware decision follows.

A coarse interval may skip fine evaluation only if **both** computed endpoint magnitudes plus 0.103 times the larger of the channel sample peaks are no greater than the best magnitude already found for that channel. For a width of 1/8 the curvature cost is D/512. Adding two tails, the coarse endpoint error and E for the fine result gives less than 0.101907 times that channel's M. The larger peak is already available from the file validator. The slack covers comparison arithmetic. Equal maxima retain the first index. When the entire input is zero all intermediate values are exactly zero. The check cannot skip reading, validating, accumulating differences or checking for cancellation.

For this experiment require byte-identical reports, the same refusals and identical failure handling on every paired fixture. Use two warm-up pairs and 30 measured pairs alternating order, a new child each time. For CPU deltas use the 9th and 22nd sorted within-pair differences as a descriptive interval for the median. For independent continuous draws the binomial coverage would be 98.38%. These consecutive launches share the machine, so the range is descriptive only. Require the upper end below zero for every multi-frame workload, and no higher than +0.10 ms for one frame. Also require no increase above 5% for median elapsed, 10% for nearest-rank p95 elapsed or 64 KiB for peak process memory, allowing an absolute 0.30 ms for short elapsed comparisons. Inspect maxima and failures separately. If any case misses, retain the reference. These are experiment decisions, never elapsed-time test assertions.

### Local measurements

Run `BLOOD_JOBS=2 python3 -B tests/band_cost.py --runs 30` after building the fixture libraries. The paired runs include startup, reading, calculation where present, cancellation checks, reporting and exit. Before timing, interrupt both children during input and at output. Verify the source and exact report bytes in every pair. Check the reported time against direct kernel evaluation and the separate gap against integer differences. The measured child uses a fixture to read its own Linux VmHWM on exit.

The cases are one S16 frame at 44100 Hz, 4097 sparse S24 frames at 48000, 8193 sparse S32 frames at 44100, 8193 silent S32 frames at 96000, 8193 dense S32 frames at 88200, 8193 alternating signed S16 endpoints at 48000, and 960000 constant S32 endpoint pairs at 96000. The sparse cases have an adjacent pair in FL at the end and a second pair in FR around the midpoint. Dense channels nearly cancel, at 0.41 cycles per input frame. All are synthetic stereo.

On 2027-01-01 UTC an ordinary account with no sound devices ran the tests on Linux x86-64 7.0.0-56-generic, Intel i9-9900K, 16 available logical CPUs and powersave governor. Blood 0.0.29, Clang 19.1.1, generic CPU, ALSA 1.2.11, Python 3.12.3. Soft limits were 8388608 stack bytes and 4096 files, with no address space, data or CPU time limit. No changes to machine settings. The monotonic wall clock and child user plus system CPU include the running process and its instrumentation. Neither includes compilation. Allocation counts, cold-cache behavior and other hosts are unmeasured.

Cells show control / trial, medians in milliseconds unless marked. MAD is the median absolute deviation. p95 uses observation 29 of 30 ordered values. Memory is KiB. ΔCPU is the median of within-pair differences. The last column counts pairs with lower trial CPU. Raw process observations, including individual user and system times, faults, context switches, inputs by hash and warmups, remain under ignored `build/` locally.

#### Validation / serial reconstruction

The first timed run started at 03:51:54 UTC on `b264509` plus inputs `06146d4c1c3a324ec4f3e2a43a558d80137cfbd36a93cd8bcb15ef5dd26b66e5` by the [progress command](../progress.md#inputs-and-offline-verification). One-minute load went from 17.32 to 17.94. Validation returned only the frame count and maximum magnitude in transfer units. The extra cost includes different report generation. Validation executable SHA-256 was `9dc1c262f20e8ab191133d0b02b063502a53c5d9298d187fe3ec3d74a79f37fd`, serial `73550eb746d50da7001f8295a32489447d5b279f19cca1577da6a79b35691226`. Raw `build/band-serial-7dfa6d16-5326-43ba-af25-cee30f4bcb21.json` has SHA-256 `a722b9bb838ffc6401f4978004ef81f163485b1a5e20c8c0cab67034ca4d3eaf`.

| Case | CPU | CPU MAD | Elapsed | p95 | Max elapsed | Peak KiB | Max KiB | ΔCPU | ΔCPU range | Wins |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| one | 1.253 / 1.7305 | 0.1745 / 0.271 | 1.55287 / 2.0782 | 2.75568 / 3.35945 | 2.96584 / 3.58273 | 2508 / 2572 | 2544 / 2608 | +0.5105 | +0.374 to +0.622 | 0 |
| tail | 1.337 / 17.643 | 0.1645 / 2.2025 | 1.8135 / 18.3897 | 4.23747 / 29.2793 | 6.54521 / 50.83 | 2604 / 2624 | 2608 / 2660 | +16.512 | +14.804 to +18.474 | 0 |
| sparse | 1.5695 / 37.9855 | 0.1015 / 0.7405 | 3.08322 / 40.793 | 6.63166 / 49.8631 | 10.6741 / 65.2368 | 2604 / 2656 | 2640 / 2692 | +36.427 | +35.274 to +36.995 | 0 |
| silence | 1.5375 / 38.7025 | 0.1045 / 0.2535 | 3.56327 / 43.8817 | 8.41287 / 59.3847 | 8.60479 / 59.3974 | 2604 / 2656 | 2640 / 2692 | +37.096 | +36.904 to +37.32 | 0 |
| dense | 1.5635 / 38.245 | 0.0785 / 0.9485 | 3.00654 / 41.7259 | 5.40702 / 64.1314 | 9.29823 / 148.144 | 2636 / 2688 | 2640 / 2692 | +36.596 | +32.205 to +37.107 | 0 |
| alternating | 1.4925 / 38.1505 | 0.0815 / 0.676 | 1.91725 / 39.9958 | 5.31093 / 55.2872 | 5.80453 / 189.548 | 2556 / 2608 | 2592 / 2644 | +36.619 | +35.673 to +37.272 | 0 |
| maximum | 14.9095 / 4046.67 | 0.4045 / 137.344 | 16.5012 / 4178.68 | 35.1108 / 4763.29 | 44.6403 / 4814.53 | 10056 / 10092 | 10076 / 10128 | +4034.6 | +3868.8 to +4143.6 | 0 |

#### Serial / screened reconstruction

Run `BLOOD_JOBS=2 python3 -B tests/band_cost.py --screen --runs 30`. The second run started at 03:57:10 UTC on `b264509` plus inputs `cfb3cd02e745eff7a7c895166f49bd3d9badb5aaa17a2fec408fe23fcbccbd7e`. Both sides used the same new test executable, SHA-256 `9ec23f19cc4b1814479ca1575ec4673d3d58befd0f23558bb20978b01a185379`. Both series used profile fixture `a3adeb592f56740dd2e8e2ab8b35fcc083e84b94140b1e717e32a883b3489dce`. Raw `build/band-screen-b2bd0723-95ae-4942-8df3-07e1c45440f0.json` has SHA-256 `bcdf5f6dbf30cd16c43374bad3d490e021e0d441d5d97f6496d942abf279a581`. The load changed from 12.97 to 8.69. Compare pairs within the same run. Even the serial timing differed substantially between runs.

| Case | CPU | CPU MAD | Elapsed | p95 | Max elapsed | Peak KiB | Max KiB | ΔCPU | ΔCPU range | Wins |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| one | 1.4785 / 1.3405 | 0.2555 / 0.1695 | 1.70439 / 1.53211 | 2.30423 / 2.0337 | 2.37539 / 2.121 | 2578 / 2604 | 2608 / 2608 | -0.1375 | -0.254 to -0.063 | 28 |
| tail | 12.9585 / 11.506 | 0.1115 / 0.143 | 13.1751 / 11.7088 | 13.8732 / 12.7109 | 13.8859 / 13.0355 | 2624 / 2624 | 2660 / 2660 | -1.442 | -1.573 to -1.326 | 29 |
| sparse | 24.844 / 21.7855 | 0.693 / 0.302 | 25.0469 / 21.9888 | 26.3164 / 23.1519 | 26.3704 / 23.2268 | 2656 / 2656 | 2692 / 2692 | -2.994 | -3.3 to -2.754 | 30 |
| silence | 23.5645 / 12.294 | 0.1465 / 0.0865 | 23.7503 / 12.4715 | 24.8739 / 13.328 | 25.0944 / 13.3494 | 2688 / 2688 | 2692 / 2692 | -11.256 | -11.348 to -11.165 | 30 |
| dense | 23.546 / 16.0105 | 0.145 / 0.1155 | 23.743 / 16.1963 | 24.3838 / 17.353 | 25.7445 / 17.5089 | 2656 / 2668 | 2692 / 2692 | -7.577 | -7.684 to -7.385 | 30 |
| alternating | 23.728 / 12.4265 | 0.2645 / 0.1115 | 23.9311 / 12.5902 | 30.0555 / 16.2826 | 37.8821 / 16.972 | 2608 / 2608 | 2644 / 2644 | -11.318 | -12.163 to -11.09 | 30 |
| maximum | 2799.86 / 1347.53 | 103.082 / 22.9485 | 2800.5 / 1347.86 | 3051.83 / 1447.45 | 3514.93 / 1545.11 | 10092 / 10092 | 10128 / 10128 | -1404.3 | -1529.1 to -1358.5 | 30 |

All seven initial cases met the decision rule with equal report bytes. The largest change in median CPU on the same executable was 51.87% less on the maximum case. Both sides had maximum VmHWM of 10128 KiB. The p95 elapsed value went from 3051.83 to 1447.45 ms. These are process costs on one host.

**Follow-up defined after those results.** Apply the same rule to two more 8193-frame cases at 96000 Hz in S32. In `last`, both channels are zero until the last frame. In `unequal`, FL is zero before the last frame while FR alternates ±1 count. Use opposite endpoints for the final pair in the first case and the negative endpoint in FL in the second. Until the last peak, the global scale prevents the screening test from saving most of the work. These cases test the cost of the extra comparison.

The first cost invocation rejected the new `last` case as undefined. After adding both stimuli, run `BLOOD_JOBS=2 python3 -B tests/band_cost.py --screen --case last --case unequal --runs 30`. The rerun started at 04:01:17 UTC with load 8.41, ending at 8.61. The input digest was `07d81905662c083480b5a2a3b6bb0342e801dd2d1c10dda0094ef431dee87116`. Both executable and fixture hashes matched the screened comparison. Raw `build/band-edge-5432a356-6ae1-4e20-a659-3780467edbd4.json` has SHA-256 `90e09a121be408b6eb47c61f1fdc88d604d0a0edc19a21e521255fe2516ae662`.

| Case | CPU | CPU MAD | Elapsed | p95 | Max elapsed | Peak KiB | Max KiB | ΔCPU | ΔCPU range | Wins |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| last | 25.1535 / 25.419 | 0.8415 / 0.937 | 25.3631 / 25.6265 | 38.0599 / 37.3651 | 38.9347 / 37.6061 | 2668 / 2688 | 2692 / 2692 | -0.0925 | -0.463 to +0.408 | 16 |
| unequal | 25.0045 / 25.357 | 0.484 / 0.5515 | 25.2813 / 25.7104 | 65.7065 / 76.8986 | 103.195 / 145.596 | 2656 / 2688 | 2692 / 2692 | +0.3065 | -0.258 to +0.982 | 11 |

**Decision. Keep the serial reference.** Bytes matched, but both CPU intervals included increases. Unequal-channel p95 elapsed rose from 65.7065 to 76.8986 ms and the maximum rose from 103.195 to 145.596 ms. The follow-up fails the CPU criterion and the unequal case also misses the p95 criterion. The source of any individual stall is unknown. Screening remains a test-only option. These observations support no portable optimization or protective limit.

## Numerical checks on 2027-01-01 UTC

From the repository root as an ordinary account without access to sound devices, run

```sh
test ! -e /dev/snd && test "$(id -u)" -ne 0
export BLOOD_JOBS=2
make build/version.blood build/sound.so build/pcm.so build/analysis_io.so
python3 -B tests/band.py -v
python3 -B tests/peaks.py
python3 -B tests/dynamics.py
python3 -B tests/export.py
```

At the `b264509` merge, the first `Band.test_last_pair` ran against the existing 4× test filter at 48000 Hz. FL ended in two half-scale S32 words after 4095 zero frames. FR was silent. At time 4095½ the new model gives (2/π) sinc(1/80)⁸ ≈ 0.635312053109. The earlier peak plus the whole proposed allowance was only 0.634347728245. That filter uses a different window and grid. It remains a separate control. The [new disposable executable](../../../tests/band.blood.in) first had no entry file. It now reports peak 0.635312058255 at tick 524224 with no right-channel time or dB. The [builder](../../../tests/quality_build.py) rejects an ALSA dependency or dynamic snd_ imports. The separate timing harness preloads an instrumentation fixture. No new switch reaches the installed CLI.

The [independent reference](../../../tests/peak_reference.py) initially lacked the windowed model and its non-dyadic sine arguments. It now rounds both initial endpoints outward and sums the kernel directly at adaptive rational midpoints. The old exterior bound still applies since |h| ≤ |sinc|. Its curvature numerator π²(1+8/1600) is below ten, so the same [interval search and work cap](peak-budget.md#independent-continuous-model) apply. The original ideal-sinc and dynamics cases passed again.

* All 1024 exported taps and 192 weights passed their check. The maximum absolute error against the rational enclosures was bounded by 4.801 × 10⁻¹⁶. The [arithmetic checks](../../../tests/band.py) give E ≤ 8.685 × 10⁻⁶ and a total upper error ≤ 0.000408 in units of M.
* All four rates and three integer formats passed signed endpoint, one-count, silence and translation tests. An opposite pair at half scale had an exterior maximum near tick −23. The largest difference between the grid result and either independently enclosed endpoint on 24 noise and sinusoid cases was below 0.00004002 M. These are specific tests in addition to the model-dependent error budget.
* The 1025-frame raised-cosine test swept all 128 offsets in both slots using a carrier at 5/32 cycles per frame. Every tick matched the intended center. The largest observed difference from the unquantized periodic peak of 0.5 was 5.947 × 10⁻¹⁰ or less. The allowance against ideal sinc reached 0.01147. This offset check includes windowing and integer rounding.
* At 960000 frames on opposite constant S32 endpoints, the absolute grid peaks were 1.1399794593 and 1.1399794588. Both occurred 53 ticks inside an end. Symmetric mathematical maxima need not select the same end after rounding. The separate allowances were about 0.21952. Silence, invalid alignment, cancellation during reading and computation, output interruption, a closed pipe and a full destination have their own checks.
* For the [reflected 64-word counterexample](peak-budget.md#what-the-finite-filter-missed), the new interval is approximately [0.646502, 0.646626], while the ideal peak exceeds 0.86409. The extra allowance is about 1.30570. The two results use different kernels. The new interval alone would miss a 0.75 ceiling under ideal reconstruction.
* The [Q10 fixture](../../../tests/export.blood.in) produced 4097 stereo frames in separate calls of up to 251 frames each. The dithered calls used block size 37, with seeds 7 and 83 advanced by modular powers at each process boundary. Every final S16 word matched the independently rounded rational result. This checks explicit initial states across processes and continuity inside each call. The last FR pair changed from 16383.5 twice to 16384 twice with rounding, and to 16384 then 16383 with the selected dither. The grid peaks were 0.6353120583 and 0.6352971801. The undithered ideal result crossed 0.63661 after rounding, an excess the new interval alone misses. Its separate allowance of 0.07085 leaves the decision unresolved. No file sink, normalization or protection was enabled.

The initial benchmark command was missing, then the shared process timer rejected a timeout parameter. The timer retains the five-second default and the new benchmark uses a 90-second bound. The first screening case returned status 1 until the test executable accepted the experiment. Its benchmark then returned usage until it could run a matched comparison. The [paired runner](../../../tests/band_cost.py) checks identical report bytes on every screened pair, including warmups.
