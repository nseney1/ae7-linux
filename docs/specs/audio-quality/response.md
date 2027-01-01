# Bounding the converter response between measured frequencies

## Scope and criteria

**2027-01-01 UTC, Q07 and Q15.** The [earlier sampled response](rendering.md#q07-conversion) used selected frequencies and independent Python coefficients. It did not bound excursions between those frequencies. For the [four-rate converter](../../../tests/resample.blood.in) ask whether the actual finite binary64 coefficients meet the [proposed response limits](algorithms.md#rate-conversion) over the whole specified passband and stopband. Use a separate disposable Blood program with generated coefficients only, no file operand, sound imports or persistent output. Measure the cost of evaluating this bound separately from converting samples. Keep the serial converter and equal-rate bypass unchanged.

Freeze the 12 unequal rate pairs. Require at most 0.01 dB peak-to-peak ripple through 0.9 times the smaller Nyquist frequency, at most 0.01 dB DC error for each interpolation phase and amplitude no greater than 0.00001 from the smaller Nyquist through the virtual Nyquist. Leave the transition region outside both limits. Report observed grid values and conservative limits separately. A failed bound is inconclusive unless an actual response outside the limit is found. No conformance, transient, alias-free output, protective ceiling or live qualification follows.

Use a negative control on 96000 → 48000 Hz. Add a raised-cosine-tapered cosine at 1.25 times the smaller Nyquist to the normalized taps. With centered index r, add `10⁻⁶ cos(πr × 1.25/2) cos(πr/(2D))¹²`. The preliminary independent Python calculation left the old maximum sampled stopband level unchanged at −140.8213 dB but gave −82.8308 dB at 1.25. Require the whole-band check to reject this control and a direct sum to show an actual violation. Keep this deliberately altered filter separate from the converter.

## Conservative estimates before testing

For reduced output/input ratio P/Q, write W = max(P,Q), D = 160W. Take N as the smallest power of two at least 16D. Compute a centered response at all integer k from 0 to N/2 by the [generic radix-2 transform](../../../tests/radix2.blood.in) of the realized coefficients with center moved to index zero, normalized by P. In the following definition u is real, in grid steps.

```text
F(u) = sum over r = −D…D of (h[D+r] / P) exp(−2πi r u / N)
```

Use distance to 1 in the passband and to 0 in the stopband. Keep both complex components, including any asymmetry introduced by phase normalization. At a grid point bound the magnitude of the error by the sum of absolute real and imaginary parts. Check through `floor(9N/(20W))+4` for passband and from `floor(N/(2W))−3` for stopband. Reflection by conjugation covers negative frequencies near DC and frequencies beyond virtual Nyquist. Record the worst actual grid point inside each band separately from the enlarged range used in the bound.

For a point k+x with 0 ≤ x ≤ 1 use the eight nodes k−3 through k+4. The [NIST interpolation remainder](https://dlmf.nist.gov/3.3) for a real smooth function also applies to any fixed real projection of this complex response. Choose the projection along the error at the point in question. The sum of absolute interpolation weights is below 11. To see this, for each node j from −3 to 4 bound every other factor |x−t| by max(|t|,|1−t|) and divide the product by (j+3)! (4−j)!. Sum these eight bounds. The full node product is at most (0.5 × 1.5 × 2.5 × 3.5)² < 44 by pairing nodes symmetric about 0.5. The eighth derivative has magnitude at most (2πD/N)⁸ times the normalized absolute tap sum. Require this sum below 4 with rounding margin. For enlarged-grid maximum E, use the following upper bound in each band.

```text
11 × (E + 10⁻⁸) + 4 × 44 × (44D/(7N))⁸ / 8! + 10⁻¹²
```

The last term allows for final bound evaluation. With passband bound B below 1, the ripple is at most 20 log₁₀((1+B)/(1−B)). Compute the DC deviation from unity independently for each phase, with a 10⁻¹⁰ absolute guard. Compare the resulting intervals to the limits in Python. Retain sufficient margin for final decimal reporting.

### Numerical assumptions

Assume finite binary64 arithmetic, round to nearest, no reassociation and unit roundoff 2⁻⁵³. These are conditional engineering bounds. They are not an audit of the compiler or floating-point environment. Measure the response of the realized taps, regardless of the accuracy of their design formula. Compute transform rotations from the [sine and cosine series](https://dlmf.nist.gov/4.19) through degrees 33 and 32 on [0, π]. With at most 2²⁰ grid points the truncation errors are below 3 × 10⁻²¹. In each term, propagation of the rounded angle, its square, the recurrence and summation costs fewer than 200 unit roundoffs per absolute term, even counting reuse of rounded factors. The sums of absolute terms are each below 24. Allow 10⁻¹¹ per component including the rounded value of π. The common transform input and twiddle construction must be the same in every trial.

The error of a butterfly can be bounded using the two contributing absolute tap sums. Addition propagates the two errors. Complex multiplication by a unit rotation preserves the exact vector norm. Approximation of the rotation costs at most twice the component error times the contributing norm. With rounding of products and sums, allow growth by a factor of 1 + 3 × 10⁻¹¹ per stage relative to the sum of the contributing magnitudes, starting with one rounded scaling. Over 20 stages with tap sum below 4 the accumulated vector error is below 3 × 10⁻⁹. Reserve 10⁻⁸ per grid value including computing the component distance. Underflow at the normal boundary would add less than 10⁻³⁰⁷ per basic operation. The absolute-sum and phase checks have far fewer than 110000 additions per sum. Require a measured normalized absolute tap sum ≤ 3.99.

## Independent and cost checks

Compare observed maxima at their exact indices to Python direct complex sums from separately prepared coefficients. Check the interpolation constants in rational arithmetic, the entire smallest grid with a separate summation and off-grid probes inside both bands. Check each phase and the two closed band edges. Refuse wrong rates, shapes, interruption and output failure without retaining any input or coefficients. Report a bounded aggregate only. No timing assertions.

Use a generic, ordinary account without host audio. For each rate pair compare coefficient creation and phase checks against those same operations plus the response study. Use two alternating warm-up pairs, then 30 alternating measured pairs, with all starts and teardown included. Preserve raw observations. Follow the [file study](file-spectrum.md#method-and-comparisons) for paired intervals, variation, p95 elapsed, maximum resident memory, faults and switches. No parallel project builds during timing. This extra check is an offline validation cost. Never add it to normal analysis or conversion.

## Results on 2027-01-01 UTC

`python3 -B tests/response.py -v Response.test_hidden_peak` initially failed. The [old test executable](../../../tests/resample.blood.in) returned 1 and `invalid rate` on the new grid request. A [separate program](../../../tests/response.blood.in) now checks the same converter taps. The first six subprocess tests passed. The cost test then failed with a missing runner. After adding the [paired comparison](../../../tests/response_cost.py) all seven [response tests](../../../tests/response.py) passed in 22.536 seconds.

All 12 filters met the conditional digital limits. The narrow negative control failed. At bin 2560 of 8192 the stopband error reached −82.83076 dB. The independent direct sum confirmed the violation despite the old sparse maximum of −140.8213 dB. Neither the control nor any additional grid is part of the production CLI. No rate conversion is enabled by analysis.

### Band and phase results

The program used the stricter sufficient thresholds of 0.00057 for the passband deviation and 0.00114 for the guarded phase deviation. These correspond to at most 0.009902 and 0.009908 dB respectively. Check both dB conversions and the interpolation constants independently in Python. The largest observed phase deviation was 3.553 × 10⁻¹⁵. After adding the absolute allowance, its level error is below 8.687 × 10⁻¹⁰ dB. The normalized absolute tap sum stayed below 2.540. The largest interpolation remainder was below 3.438 × 10⁻⁷.

Each row gives the realized filter, transform length, largest absolute phase sum error and its zero-based index, and the largest sums of absolute real and imaginary error components **inside** the respective bands on the grid. The last two columns include the extra grid nodes and numerical allowances above, with rounded dB display. The full-precision upper limits across all filters were below 0.000025015 dB ripple and −116.8174 dB stopband level. In total 2,637,836 nonnegative frequency points, including both ends of each half spectrum, contributed to these comparisons. The transition region has no specified response. The result applies to the normalized finite prototype, with the numerical assumptions above. It cannot bound every sample peak or the combined energy of several aliases in a rendered file.

| Case | Hz | P/Q | N | Phase error (index) | Pass grid | Stop grid | Ripple dB | Stop dB |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 44100 → 48000 | 160/147 | 524288 | 2.44e-15 (39) | 8.91331e-08 | 8.8873e-08 | 2.501455e-05 | -116.8174 |
| 2 | 44100 → 88200 | 2/1 | 8192 | 1.55e-15 (1) | 9.08181e-08 | 9.09781e-08 | 2.026705e-05 | -118.6480 |
| 3 | 44100 → 96000 | 320/147 | 1048576 | 2.89e-15 (77) | 8.91331e-08 | 8.8873e-08 | 2.501455e-05 | -116.8174 |
| 4 | 48000 → 44100 | 147/160 | 524288 | 2.33e-15 (109) | 8.91331e-08 | 8.8873e-08 | 2.501455e-05 | -116.8174 |
| 5 | 48000 → 88200 | 147/80 | 524288 | 2.44e-15 (138) | 8.65949e-08 | 8.85264e-08 | 2.232566e-05 | -117.8560 |
| 6 | 48000 → 96000 | 2/1 | 8192 | 1.55e-15 (1) | 9.08181e-08 | 9.09781e-08 | 2.026705e-05 | -118.6480 |
| 7 | 88200 → 44100 | 1/2 | 8192 | 8.88e-16 (0) | 9.08181e-08 | 9.09781e-08 | 2.026705e-05 | -118.6480 |
| 8 | 88200 → 48000 | 80/147 | 524288 | 2.89e-15 (56) | 8.65949e-08 | 8.85264e-08 | 2.232566e-05 | -117.8560 |
| 9 | 88200 → 96000 | 160/147 | 524288 | 2.44e-15 (39) | 8.91331e-08 | 8.8873e-08 | 2.501455e-05 | -116.8174 |
| 10 | 96000 → 44100 | 147/320 | 1048576 | 3.55e-15 (132) | 8.91331e-08 | 8.8873e-08 | 2.501455e-05 | -116.8174 |
| 11 | 96000 → 48000 | 1/2 | 8192 | 8.88e-16 (0) | 9.08181e-08 | 9.09781e-08 | 2.026705e-05 | -118.6480 |
| 12 | 96000 → 88200 | 147/160 | 524288 | 2.33e-15 (109) | 8.91331e-08 | 8.8873e-08 | 2.501455e-05 | -116.8174 |

### Cost of checking the filter

A two-pair functional comparison and a measured comparison gave identical filter summaries, including the modified negative control. Each also checked three interruption paths per rate pair. Only the measured run below had no concurrent project build. These costs include setup, startup, output and teardown without processing any PCM frames. Results for coefficient preparation and phase checks alone appear first, followed by those operations plus the grid. Each row used 30 alternating pairs after two warm-up pairs. Times are ms, reported as medians, paired CPU difference with 10th to 21st ordered differences, CPU median absolute deviation, median elapsed, nearest-rank elapsed p95 and maximum elapsed. Memory is the highest process VmHWM in KiB.

| Case | CPU | Δ CPU (interval) | CPU MAD | Elapsed | p95 | Maximum | Peak KiB |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 2.3915 / 47.7665 | +45.4180 (+44.3870 to +46.4550) | 0.0655 / 1.8455 | 2.5415 / 47.9621 | 2.7404 / 55.5366 | 2.7629 / 62.0602 | 2908 / 15196 |
| 2 | 0.7205 / 1.1585 | +0.4395 (+0.4170 to +0.4570) | 0.0165 / 0.0170 | 0.8351 / 1.2873 | 0.9211 / 1.3832 | 2.0390 / 1.6053 | 2516 / 2708 |
| 3 | 3.8680 / 102.9395 | +99.1310 (+97.5430 to +102.0590) | 0.0765 / 2.9520 | 4.0351 / 105.7717 | 35.6972 / 151.0070 | 46.2905 / 246.4353 | 3312 / 27888 |
| 4 | 2.3745 / 46.9505 | +44.5845 (+43.8400 to +45.3350) | 0.0320 / 1.0670 | 2.5330 / 47.2764 | 2.6401 / 52.5384 | 2.6555 / 52.6576 | 2908 / 15196 |
| 5 | 2.2850 / 44.3145 | +42.0465 (+41.2710 to +42.3860) | 0.0665 / 0.8340 | 6.5627 / 47.5611 | 23.7233 / 73.1540 | 40.0561 / 140.8031 | 2876 / 15164 |
| 6 | 0.6780 / 1.1275 | +0.4470 (+0.4370 to +0.4620) | 0.0205 / 0.0185 | 0.8292 / 1.2697 | 0.8921 / 1.3208 | 0.9183 / 1.3298 | 2516 / 2708 |
| 7 | 0.7025 / 1.1615 | +0.4495 (+0.4400 to +0.4560) | 0.0245 / 0.0240 | 0.8418 / 1.2924 | 0.9510 / 1.3839 | 0.9953 / 1.4093 | 2516 / 2708 |
| 8 | 2.1785 / 43.5385 | +41.3485 (+40.8890 to +42.0310) | 0.0555 / 0.9600 | 2.3290 / 43.7048 | 2.4904 / 46.4286 | 2.5689 / 46.7797 | 2876 / 15164 |
| 9 | 2.3075 / 44.9705 | +42.6695 (+42.0710 to +43.1110) | 0.0555 / 0.7970 | 2.4508 / 45.1263 | 2.5604 / 52.0956 | 2.8332 / 54.0920 | 2908 / 15196 |
| 10 | 4.0045 / 118.1150 | +114.1315 (+110.6800 to +118.9920) | 0.0495 / 5.2825 | 4.1623 / 118.6242 | 4.4382 / 143.0596 | 6.8944 / 307.2846 | 3308 / 27884 |
| 11 | 0.7815 / 1.2255 | +0.4475 (+0.4260 to +0.4710) | 0.0245 / 0.0165 | 0.9293 / 1.3746 | 1.0365 / 1.4817 | 1.0490 / 1.5524 | 2516 / 2708 |
| 12 | 2.4040 / 50.6570 | +48.2740 (+46.0860 to +50.1800) | 0.0615 / 2.5050 | 2.5822 / 50.8687 | 3.7140 / 59.0646 | 14.2691 / 74.8783 | 2908 / 15196 |

Across 360 measured pairs there were 1,633,343 minor and zero major faults, 782 voluntary and 260 involuntary switches. The largest median paired cost was +114.1315 ms for 96000 → 44100 Hz. Grid sizes with the same tap count can still have different process tails. The largest process peak was 27,888 KiB. The long transform checks for cancellation immediately before and after its butterfly stages. Cancellation during a transform can wait for its completion. This work stays in the offline comparison.

The measured run was 09:46:48–09:47:09 UTC on an Intel i9-9900K with 16 available logical CPUs, Linux 7.0.0-56-generic, generic Blood 0.0.29 and Clang 19.1.1. The one-minute load changed from 7.79 to 6.99. The visible governor was powersave with balance_performance preference. CPU, address space and data limits were unlimited, stack and descriptor soft limits 8 MiB and 4096. Cgroup ceilings were unavailable. The monotonic clock reported 1 ns resolution. No deadline or cross-host performance conclusion follows.

| Component | SHA-256 |
| --- | --- |
| Working inputs based on `af897f16a7846d9b06fad8bd04f3d98e5f3d929b` | `83a68f9b620c9e58caeccfcd6382d42cb9e1a9731e838789d044abedac43fa8d` |
| Disposable response program | `7070b62990ce4ff6c70edec2023fd45b8803162a65fe0ae5fd16b8589d52601b` |
| Memory observer | `406fd57b1d6d9842a2a9ae878b32336255d933e7d789344478d58b0abd58f8d0` |
| Fault boundary | `dd24af6f57dedbd06f54c6cee3e0a8d9d5960085561595b5281f04e0891087ae` |
| Local two-pair `build/response-smoke-5d130c34-67bf-4a20-bc16-fc8ba0155691.json` | `7d4f34bd96234969e4b7118894109297f0506f8fd882aab7b76d7630595bb268` |
| Local 30-pair `build/response-measured-b5faa7e3-26bb-4b95-8a34-59b4a593f2ad.json` | `aee4e3d0b573da493830fe8259ea151f38e4db9f4988cc3b897c43612d346fa9` |

### Reproduction

Use the [device-free account](../progress.md#inputs-and-offline-verification) from the checkout. The programs generate filters from the existing test sources. The last two commands print JSON. Preserve each observation separately.

```sh
export BLOOD_JOBS=2
make build/pcm.so build/analysis_io.so
python3 -B tests/response.py -v
python3 -B tests/response_cost.py --runs 2
python3 -B tests/response_cost.py --runs 30
```
