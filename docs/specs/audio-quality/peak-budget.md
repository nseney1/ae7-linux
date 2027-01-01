# Reconstruction and final integer trials

On 2027-01-01 UTC the development tree at `d7a0078` plus local changes produced a counterexample to using the experimental peak meter for protection. **The estimate missed about 3.29 dB on one synthetic vector.** That value is a measured shortfall on this input. It provides no upper bound for other inputs. The [file command](../../commands.md#offline-analysis) continues to report only the v1 sample facts. No processing, file delivery, device testing or listener recommendation follows.

## Reproduction

Run from the repository root with [the verified tools and source](evidence.md) and no sound devices. These tests build temporary executables with no ALSA imports. Each source is synthetic. No external vectors were used. See [source scope and rights](evidence.md#source-checks).

```sh
set -e
test "$(id -u)" != 0
test ! -e /dev/snd
export BLOOD_JOBS=2
make build/version.blood build/sound.so
python3 -B tests/peaks.py -v
python3 -B tests/dynamics.py -v
python3 -B tests/export.py -v
```

### First failures

* `Peaks.test_quantized_stereo` failed in 36 subcases. The first trial supported S32 only and lacked separate sample peaks, the right-channel dB and index and an explicit qualification state. The [finite trial](../../../tests/peaks.blood.in) now checks both slots in all three formats at all four rates. It reports the original sample peak separately from the estimated magnitude, dB and signed time index relative to frame zero. A silent slot has null dB and index. Qualification stays false.
* `Dynamics.test_finite_filter_miss` could only report an unknown allowance for three actual overages in a different model. The analytic tests initially lacked the reference module. The [independent interval calculation](../../../tests/peak_reference.py) now distinguishes a proven excess, an interval straddling the limit and an unknown allowance. Every case refuses protection.
* `Dynamics.test_final_words` then misclassified the opposite pair at 44100 Hz. The test used a 4× estimate where the executable uses 8×. It now reads measured results from the actual disposable executable at each rate and checks against independent scatter convolution.
* `Export.test_continuity` and `Export.test_seeded_error` initially returned usage status 2 for the new block request. The [synthetic quantizer](../../../tests/export.blood.in) now holds the two channel states outside its block function. An invalid final word fails with empty stdout. The [separate file fixture](private-delivery.md) accepts only a known dry pattern.
* `Export.test_directory_close` injected a late error from closing the directory used for exclusive creation. On success, that error replaced the delivery status. On a short write, the write failure suppressed the directory failure. Explicit closure now preserves both outcomes. `Export.test_report_failure` found empty diagnostics with `/dev/full` and SIGPIPE on a closed pipe. A SIGPIPE-safe write now preserves the complete file status on available stderr and returns failure. Both tests retain the exact accepted bytes, either 16 or seven. An unavailable stderr can still prevent delivery of diagnostics. No automatic retry or replacement follows.

## Independent continuous model

Use one channel of 1–128 signed integers with 16, 24 or 32 bits. Set all other samples to zero. In source counts let `y(t) = Σ x[j] sinc(t−j)` with `sinc(u) = sin(πu)/(πu)` and value 1 at zero. The reference encloses the supremum of `|y|` over real sample times, including the infinite tails. It returns rational endpoints divided by the signed full-scale magnitude. The finite filter has its own window, phase normalization and time grid. A physical decoder or converter may have another response.

1. Let `M = max |x|` and `A = Σ |x|`. Silence returns exactly zero. At distance at least `ceil(A/(3M))` outside the input, the magnitude is bounded by `A/(π × distance) < M`. The integer samples already attain M.
2. Within those endpoints start at every integer. From `sinc(t) = ∫₀¹ cos(πvt) dv`, the magnitude of the second derivative of y is at most `π²A/3`. Over width h, linear interpolation differs from y by at most this curvature bound times `h²/8`. Thus the larger endpoint magnitude plus `10Ah²/24` is an upper bound. Apply the remainder to the signed function before taking absolute values.
3. Split the interval with the largest upper bound. At a noninteger midpoint factor out `sin(πt)/π` and sum `(−1)^j x[j]/(t−j)`. Use integer bounds with 80 fractional bits, rounding each signed term down and charging one unit for it. Fold the absolute sine argument into [0, ½]. Bound π by alternating arctangent sums in Machin’s identity, then enclose the sine series between consecutive partial sums. Products and divisions round outwards.
4. Retain the largest lower bound and the largest upper bound across the partition. Require a width at most `M × 2^−24` before scaling. Refuse a result after 16384 splits or exhausted dyadic precision if the width is still too large. The cap is a work limit. A refusal does not bound the error of a returned estimate because it returns no estimate.

**Analytic controls.** For a positive count a, form `h[j] = (−1)^j a` for `j = 0…m−1` and concatenate reversed h with h. Centering at `m−½` gives the real spectrum `a(1−(−1)^m cos(2mπf))/cos(πf)` for `|f| < ½`. Its constant sign makes the triangle inequality tight at the center. Changing polarity preserves the absolute maximum. The exact peak in counts is `(4|a|/π) Σ 1/(2j+1)`. Tests at m = 1, 3, 32 and 64 use an independent decimal bracket for π, including a one-count input. Opposite half-scale words stay within 0.5 between the samples, but reach `6√2/(5π)` at time −¼. This checks an exterior peak and translation. Independent review also checked the interval arithmetic and polarity.

## What the finite filter missed

The [test grid](../../../tests/peaks.py) uses 97 S32 samples per tone at amplitude 0.8, frequencies 0.03, 0.19, 0.32, 0.41, 0.45 and 0.48 cycles per sample, and phases 0.1, 0.4 and 0.7 radians. Each row gives the largest reference minus estimate in dB among 18 cases. The 32× reference uses a longer radius-48 window from the same family. The final column uses the continuous model. Displayed endpoints are rounded out at the indicated precision. Only the rational linear bounds use directed arithmetic. The dB conversions are descriptive.

| Input Hz | Factor | 32× finite reference | Continuous model |
| ---: | ---: | ---: | ---: |
| 44100 | 8 | 1.217804 | 0.9783157 to 0.9783163 |
| 48000 | 4 | 1.217804 | 0.9783157 to 0.9783163 |
| 88200 | 4 | 1.217804 | 0.9783157 to 0.9783163 |
| 96000 | 2 | 2.154900 | 1.8226596 to 1.8226600 |

Keep the [sampled passband and stopband](evidence.md#q03q07) separate from these near-Nyquist challenges. In particular, the following inputs reach outside the sampled passband. The test FIR has a 16-frame group delay, zero extension, a 33-frame history and a full tail. It agrees with direct convolution to within 10⁻¹¹ full scale on the tested short vectors.

| S16 channel in source counts | Finite magnitude at 8× / 4× / 2× | Continuous magnitude |
| --- | --- | --- |
| 16384, 16384 | 0.634098 at all three | 0.63661977 to 0.63661980 |
| 16384, −16384 | 0.540191 / 0.537541 / 0.500000 | 0.54606338 to 0.54606341 |
| Mirrored sequence above with a = 8192 and m = 32 | 0.591456 at all three | 0.86409780 to 0.86409782 |

The last row gives approximately 3.292814 dB of under-read. Increasing the sampling factor alone left that miss intact. None of these results qualifies a protective margin or a standards meter.

## After quantization

[The final-word test](../../../tests/dynamics.py) runs the 48 kHz unity fixture and passes its output to ties-to-even rounding or deterministic triangular dither. It then packs the exact resulting words as synthetic stereo S16 and interprets those bytes separately at each meter rate. This tests the meter at four rates. Dynamics still has one test rate.

For a right-channel pair at 16383.5 target units, the exact pre-round values fit S24. The upper bound before rounding was below 0.63660037 full scale. Rounding both values to 16384 put the lower bound above 0.63661977. The proposed limit 0.636610 lies between them. The finite estimate misses the crossing. The closer threshold 0.63661978 intersects the final interval and the trial refuses an unresolved result. Dithering two silent frames with seeds 7 and 83 yields interleaved words `−1, 0, 0, 1`, exceeding a half-count sample limit.

### Dither and continuity

[The export tests](../../../tests/export.py) compare every output with independently indexed modular draws and exact rational rounding. For 256 stereo frames ending at the reserved positive and negative margins, sizes 1, 2, 31, 37, 64, 127, 255 and 256 frames gave identical results. The 32 [seed pairs and signals](evidence.md#q08q10) match both single-batch and 37-frame processing including the partial tail.

The rectangular 256-point DFT of each error sequence covers DC to Nyquist with no detrending. Divide squared magnitude by 256, double paired bins, share interior boundaries equally and divide each band sum by 64. The mean of the four band results must equal the channel mean square within 10⁻¹² LSB². Each band spans one eighth of the input rate. The predeclared screen for each mean was 0.18–0.32 LSB². The nominal intervals use the same pair-level method as the earlier single-bin experiment.

| Band from DC | Dry FL | Dithered FL mean [interval] | Dry FR | Dithered FR mean [interval] |
| --- | ---: | --- | ---: | --- |
| 0 | 0.235847 | 0.253334 [0.234555, 0.272114] | 0.228921 | 0.251763 [0.236768, 0.266758] |
| 1 | 0.059797 | 0.247707 [0.233136, 0.262278] | 0.026386 | 0.260790 [0.244873, 0.276707] |
| 2 | 0.023689 | 0.253579 [0.237233, 0.269924] | 0.016978 | 0.249606 [0.235312, 0.263901] |
| 3 | 0.016604 | 0.242023 [0.231365, 0.252681] | 0.011623 | 0.263059 [0.249125, 0.276992] |

The dry comparison rounds the same ramp and decaying sine without dither. These are deterministic trials on two signals. Broad bands can hide narrow tones. The intervals carry no family-wise guarantee or evidence of independent streams, perceptual benefit, noise shaping or safety.
