# Full-length ideal sinc reference

## Criteria fixed before the trial

**2027-01-01 UTC.** The [finite meter](peak-budget.md) missed a generated peak by about 3.29 dB in the ideal zero-extended model. The [second model](band-model.md) can have a large uncertainty relative to that ideal. Test whether a third, independent method can enclose the ideal maximum for an entire file without a quadratic sum. Keep the three outputs distinct. No correction, protective ceiling, standards verdict or new CLI option follows.

Use one frame through ten seconds, at the four rates and three integer widths in the [analysis grid](analysis-grid.md). Work in input frames with the first sample at zero. For each slot let x be the signed integer divided by the magnitude of its negative endpoint and let N be the number of frames. Assume zero on both sides. Let M be the largest sample magnitude, f(t) the sum of x[j] sinc(t−j) and S the supremum of |f| on the real line. Here sinc(t) = sin(πt)/(πt) with sinc(0) = 1. The model has rectangular support up to half the input rate and no group delay. Offline lookahead extends over the entire file.

* For silence require exact zero with no dB estimate or peak location. Otherwise require a positive interval containing S with upper / lower at most **1.00033**, about 0.00287 dB. This is a relative width for the ideal model. The [earlier width](band-model.md#conditions-fixed-before-implementation) is relative to M for a different kernel.
* Include every integer, all 64 phases of each input cell and both tails. Report the index of a maximizing computed sample in signed ticks at 64 per input frame. Multiple extrema are possible. The tick gives the location of the observed grid value with no time accuracy claim.
* First require a reflected alternating pair to fit the existing [independent rational result](../../../tests/peak_reference.py). Require every short reference interval inside the new reported interval. Compare longer results at the returned tick with a direct sum, include the maximum length and cover each interpolation phase. Verify the actual coefficient tables separately. A discrepancy blocks the result.
* Use a serial generic Blood executable outside the shipped commands. Keep the shared reader and interruption checks. Compare the whole process with validation on the same bytes using two warm-up pairs and 30 alternating measured pairs. Record CPU, elapsed p95 and maximum, peak memory, faults, switches and the instrumented fixture. No speed claim or optimization is proposed. A failed trial stays in the record.

## Calculation

Let R = ceil(N/3). At a distance of R or more outside the file, |f| ≤ NM/(πR) < M for M > 0. Search from −R to N−1+R inclusive. Sixteen extra whole frames at each end support interpolation. The half-frame arrays have at most 3200063 entries per channel. Process channels one at a time.

For q ≥ 0 the magnitude of the half-frame kernel is 1/(π(q+½)) with alternating signs on either side. With a = q+½, substitute t = exp(u) in the integral of exp(−at) over t ≥ 0. Take h = 0.3 and k from −120 through 15. Define

```text
t[k] = exp(kh)
r[k] = exp(−t[k])
w[k] = h t[k] exp(−t[k]/2) / π
```

From the left, for every k update b[k] = x[n] − r[k] b[k]. Sum w[k] b[k] at n+½. Repeat from the right, starting at x[n+1] for the same half frame. Both sequences start from zero. This evaluates two signed geometric sums. There is no periodic wrap. Original samples remain exact.

The [real-line trapezoidal error estimate](https://epubs.siam.org/doi/10.1137/130932132) applies to g(u) = a exp(u) exp(−a exp(u)) on the strip |Im u| < 1.4. The integrand tends uniformly to zero at both ends and the integral of its absolute value along a horizontal line at offset v is 1/cos(v). The infinite sum therefore has relative error at most 2/[cos(1.4)(exp(2π × 1.4/h)−1)] < 2.3 × 10⁻¹². Below k = −120 the omitted absolute sum before division by π is at most h exp(−36.3)/(1−exp(−h)) < 2.0 × 10⁻¹⁶. Above k = 15 the first term is below 1.6 × 10⁻²⁵ even for a = ½. Further ratios are below ½. The absolute sum of the exact half-frame kernels is bounded by 2(3 + log N)/π < 11. The combined approximation cost is below 10⁻⁹ M.

## Numerical allowances

Check the reported binary64 weights and multipliers against independent high-precision exponentials. Put K = 1700000, exceeding the number of steps in either direction, and d = max(r, computed r). Bound the geometric sum by B = min(K, 1/(1−d)) and its derivative by C = min(K², 1/(1−d)²), using the finite limits at d = 1. Require 2 Σ (|Δw|B + w |Δr|C) ≤ 5 × 10⁻⁹ and 2 Σ |computed w|B ≤ 11. Use the actual upper bounds on w and d when checking. For round-to-nearest binary64 with unit roundoff u = 2⁻⁵³, each term of the expanded recurrence crosses fewer than L = 2K+150 operations. The absolute roundoff bound 11 Lu/(1−Lu) is below 5 × 10⁻⁹ in units of M. Even a subnormal absolute error per operation is negligible relative to the smallest possible nonzero M = 2⁻³¹. Reserve **2 × 10⁻⁸ S** for half-frame errors, since M ≤ S.

To bound higher derivatives, expand ω² on [−π,π] in its Fourier series. Integration by parts gives constant π²/3 and cosine coefficients 4(−1)ⁿ/n². They are absolutely summable. At ω = π the terms have one sign so the absolute sum including the constant is π². Multiplication by each cosine averages two integer translates of the waveform. The Fourier representation of each sinc thus gives sup |f″| ≤ π² S. Repeat for each even derivative to get sup |f⁽²ᵐ⁾| ≤ π²ᵐ S.

At successive spacings H = 1/2, 1/4, 1/8, 1/16 and 1/32 insert each midpoint by symmetric Lagrange interpolation on 2m adjacent nodes, using m = 24, 8, 5, 4 and 3 respectively. For each step carry forward the old error multiplied by the absolute weight sum. Add the interpolation remainder and 10⁻¹¹ S for weights and arithmetic. Verify the weights against exact fractions and use the following remainder in units of S.

```text
(πH)^(2m) × product((j+½)² for j = 0,…,m−1) / (2m)!
```

The resulting grid error is below 7 × 10⁻⁶ S. The final linear interpolation bound is π² S/(8 × 64²). If P is the computed grid maximum, return [max(M, 0.999992 P), 1.00032 P]. The slack covers rounding and gives the stated relative width. This reasoning depends on the measured tables and the arithmetic assumptions. A different build needs its own checks.

## Independent full-length maximum

For an even file of 2n frames, take n alternating signs starting at +1, preceded by their reflection. At t = n−½ all terms contribute with the same sign. The normalized magnitude there is (4/π) Σ 1/(2j+1) for j from 0 through n−1.

This point attains the largest possible magnitude for any choice of 2n inputs bounded by M. At a noninteger time consider the 2n nearest integers. Their distances give the largest possible sum of absolute weights for that phase. With v the signed offset from a half-integer, pair the distances a±v for a = j+½. The pair contributes 2a cos(πv)/[π(a²−v²)]. For |v| ≤ ½, concavity of sine on [0,π/4] gives sin(π|v|/2) ≥ √2 |v|. Consequently cos(πv) ≤ 1−4v² ≤ 1−v²/a². Each pair contributes at most 2/(πa), with equality at v = 0. Integers contribute no more than the sample maximum. This also bounds both outside tails. The proof concerns a rectangular reconstruction and finite inputs. It supplies no bound on a physical converter.

The [independent comparison](../../../tests/ideal.py) rounds every reciprocal down in units of 2⁻⁸⁰, then adds one unit per term for an upper bound. It brackets π between adjacent multiples of 10⁻²⁰. It also evaluates the returned time directly by summing all the signed terms with a single common sine. For the older [finite meter](../../../tests/peaks.blood.in), every local neighborhood of up to 33 samples occurs up to sign in a shorter 64-frame mirror, including the zero-padded ends. Direct scattering of the windowed coefficients on this short input checks the finite result independently.

## Results on 2027-01-01 UTC

The first new test required the prior windowed model to cover a 64-frame ideal-sinc result. Its upper limit was 0.6466258661 and the ideal upper endpoint was 0.8640978157. Keep the [model discrepancy](band-model.md#a-different-bound-for-ideal-sinc) separate. Two further assertions identified the older summary and coefficient layout. The [new executable](../../../tests/ideal.blood.in) runs without libasound. It returns no user path or sample data. Its test-only `--coefficients` output now gives signed integer mantissas and binary right shifts because decimal comparisons alone left a weight and a multiplier ambiguous.

The [bounds check](../../../tests/ideal_bounds.py) uses 70-digit decimal exponentials and rational error bounds. It initially failed because the program was missing. A separate regression caught the decimal-only table. Actual measured table contribution was at most 8.0060 × 10⁻¹¹ M. The absolute coefficient sum bound was 10.65262. The recurrence roundoff budget was 4.1525 × 10⁻⁹ M. Total half-frame error was below 5.233 × 10⁻⁹ M. With the larger reserved allowance, successive grid error bounds divided by S were 1.118, 1.984, 3.122, 4.648 and 6.468 parts per million. The checked guard used 896 ticks out of 1024. The nominal endpoint ratio was 1.000328002624021. Corrupted terms, shift counts, radii, floats, duplicate keys and oversized reports failed the checker.

Across 26 short channels the largest observed discrepancy at a returned tick divided by the upper limit was 2.697 × 10⁻⁸. The largest upper estimate of the under-read in that set was 0.001533 dB. The comparison against direct sums over every phase of the 64-tick grid reached 4.363 × 10⁻¹² on two 1025-frame tapered signals per phase. A marker in the final partial block, both signs, single low bits, silence, both outside tails, 128-frame and 4096-frame boundaries, source changes, malformed final words, cancellation and failed output had separate checks.

The ten-second comparisons below used signed S32 stereo. FL used magnitude 2147483647 in counts and FR magnitude 1 with opposite polarity. The first older finite invocation refused 441000 frames due to an extra 8193-frame cap. Its disposable entry point now uses the existing ten-second reader limit. At every rate a ten-second source passed, one extra frame failed and detailed traces stayed limited to 128 frames. No change to the CLI or to any processing or export limit.

**Harmonic** is the exact-model maximum divided by M, rounded for display. The two FL results are in full-scale units. The last column gives the harmonic maximum relative to the finite result in dB. The factor belongs to the finite meter. Both slots reached the indicated tick.

| Input Hz | Frames | Factor | Tick | Harmonic | Ideal FL interval | Finite FL | Under-read dB |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 44100 | 441000 | 8 | 14111968 | 9.082758061 | 9.08268539 to 9.08566454 | 2.365822595 | 11.684711 |
| 48000 | 480000 | 4 | 15359968 | 9.136706003 | 9.13663290 to 9.13962974 | 2.365822595 | 11.736150 |
| 88200 | 882000 | 4 | 28223968 | 9.524029262 | 9.52395306 to 9.52707695 | 2.365822595 | 12.096771 |
| 96000 | 960000 | 2 | 30719968 | 9.577977203 | 9.57790057 to 9.58104215 | 2.365822595 | 12.145832 |

Both channel intervals contained their independent harmonic enclosures at each rate. The largest observed relative discrepancy at the returned tick was below 6.648 × 10⁻¹². These artificial signals concentrate energy near the edge of the reconstruction band. The difference is not a general meter accuracy figure, a listening result or a recommended margin. No reference recordings, proprietary tables or equipment were needed.

## Whole-process cost

The [timing command](../../../tests/ideal_cost.py) first exited 2 because it was missing. Its test now verifies pair order, warm-ups, summaries, failure counts and cost fields without speed assertions. The [ten workloads](../../../tests/band_cost.py) comprise one S16 frame, a 4097-frame S24 tail, 8193 frames each of sparse and silent S32, dense S32, alternating S16, a last-frame S32 impulse and unequal S32 channels, followed by full-length constant S32 and the 96 kHz mirror above. The first nine inputs are shared with the earlier experiment. The local [runner](../../../tests/ideal_cost.py) adds the mirror. Use only generated signals.

From 07:48:31 to 07:53:00 UTC on Linux x86-64 7.0.0-56-generic, the one-minute host load fell from 24.52 to 8.95. The i9-9900K exposed 16 logical CPUs. Use Blood 0.0.29, Clang 19.1.1 generic and the existing fixture libraries. No other project test or build ran during timing. Control / trial use a fresh process for validation alone / validation and the complete serial calculation. Alternate order across two warm-up pairs then 30 measured pairs per input. Check the exact bytes before accepting each observation. Test interruption at input and emission on both arms outside the timed pairs.

Times in ms include startup. CPU is child user plus system. Use median absolute deviation from each CPU median. Δ is the median paired CPU difference with the 10th and 21st sorted differences in parentheses. These intervals describe this run under changing load. Elapsed uses the monotonic clock and nearest-rank p95. Memory is maximum VmHWM in KiB. The 30 observations do not support an extrapolated p99 or a deadline.

| Case | Frames | Median CPU | Δ CPU interval | CPU MAD | Median elapsed | p95 elapsed | Max elapsed | Max KiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| one | 1 | 1.4970 / 1.6865 | +0.1650 (+0.0760 to +0.2200) | 0.0645 / 0.0645 | 4.0148 / 3.8134 | 5.9587 / 6.3740 | 6.6963 / 6.6494 | 2544 / 2688 |
| tail | 4097 | 1.5445 / 22.0420 | +20.4180 (+19.7450 to +21.1230) | 0.0620 / 0.9000 | 3.2828 / 26.4998 | 7.0721 / 49.1186 | 19.0744 / 107.8761 | 2608 / 2824 |
| sparse | 8193 | 1.7345 / 45.6465 | +43.8510 (+41.2980 to +45.8290) | 0.0655 / 2.4675 | 3.2847 / 49.7610 | 6.9336 / 67.6611 | 70.1308 / 70.8371 | 2640 / 2964 |
| silence | 8193 | 1.7875 / 2.0235 | +0.2550 (+0.1860 to +0.2730) | 0.0695 / 0.0605 | 3.4260 / 3.6519 | 5.7413 / 6.9233 | 10.7850 / 7.1014 | 2640 / 2880 |
| dense | 8193 | 1.6620 / 38.2010 | +36.7780 (+34.5330 to +37.5220) | 0.1760 / 1.7625 | 2.1086 / 39.8876 | 5.1807 / 50.4146 | 6.6584 / 55.2962 | 2640 / 2964 |
| alternating | 8193 | 1.4355 / 38.7835 | +37.2670 (+30.0920 to +37.7620) | 0.0820 / 1.1975 | 1.7433 / 39.9085 | 2.8671 / 42.7082 | 2.9236 / 47.0228 | 2592 / 2932 |
| last | 8193 | 1.3795 / 46.7140 | +45.3700 (+44.9030 to +45.9340) | 0.0930 / 0.8575 | 2.7286 / 50.2223 | 25.6496 / 94.6049 | 151.4675 / 112.6539 | 2640 / 2964 |
| unequal | 8193 | 1.3160 / 43.1575 | +41.7405 (+40.5310 to +42.2940) | 0.0895 / 0.9825 | 2.1068 / 44.1580 | 4.2580 / 57.0011 | 18.6005 / 63.2270 | 2640 / 2964 |
| maximum | 960000 | 10.0550 / 3632.8380 | +3622.8515 (+3604.7340 to +3653.3620) | 0.2815 / 37.5155 | 10.5586 / 3646.1075 | 86.5883 / 4328.7163 | 104.4879 / 5712.0747 | 10076 / 35184 |
| mirror | 960000 | 10.1220 / 3753.5770 | +3742.8235 (+3639.8430 to +3796.2370) | 0.2435 / 122.9330 | 10.3560 / 3764.1304 | 201.6852 / 4397.6610 | 201.9083 / 4405.7503 | 10076 / 35184 |

The 300 measured pairs processed 59197680 input frames per arm. Across both arms there were 836115 minor faults, 0 major faults, 639 voluntary and 7922 involuntary switches. All table entries were recalculated from individual observations. The large extra memory includes a single half-frame working grid of up to 25600504 bytes. The offline reference is too costly to assume it can run inside an audio transfer deadline.

## Reproduction

Run on an ordinary account without accessible sound devices. Use a fresh output for every run. The measured tree was based on `0bd6cf4280c5c90337e64732bce6f63f8ce9acbc` with the block trial and ideal reference present. The [input digest](../progress.md#inputs-and-offline-verification) matched before and after. The measured build of the older finite meter is outside these timed pairs.

```sh
set -eo pipefail
test ! -e /dev/snd
test "$(id -u)" -ne 0
export BLOOD_JOBS=2
make build/version.blood build/pcm.so build/analysis_io.so
python3 -B tests/peaks.py -f
python3 -B tests/ideal.py -v
report=$(mktemp build/ideal-cost-XXXXXXXX)
python3 -B tests/ideal_cost.py --runs 30 >"$report"
sha256sum "$report"
```

| Item | SHA-256 |
| --- | --- |
| Working inputs | `52fca5cdddb9394649166672e705abc87a325f06e43c2196b88d35dcf786b954` |
| Validation control | `9dc1c262f20e8ab191133d0b02b063502a53c5d9298d187fe3ec3d74a79f37fd` |
| Ideal executable | `821132acadbf207ab6337b30e08e615b72f21caae7df0f545ed93dcfe56c5600` |
| Binary coefficient report | `aff942b27debc12de4db2dd93024b9d1cf7c1c93e97c3a440e508df542eb31f2` |
| Memory probe | `406fd57b1d6d9842a2a9ae878b32336255d933e7d789344478d58b0abd58f8d0` |
| Fault injector | `dd24af6f57dedbd06f54c6cee3e0a8d9d5960085561595b5281f04e0891087ae` |
| `build/ideal-cost-8cd61a7f-5660-4968-83ad-ea8054d3ad1b.json` | `40f2841813cc798b6e5a18cacae309a9515b3a641b0c92bea511944c73a9cb01` |
