# Numerical contracts and optimization experiments

The [integer reference](#integer-reference) underlies the [offline analyzer](evidence.md#offline-analysis). The other methods are experimental. Separate a mathematical reference, a production candidate and an independently implemented check. The [technical sources](research.md) explain the choices. Proposed tolerances below are **engineering gates for the experiment**. Card behavior, audible differences and standards conformance require separate evidence. Record any revised tolerance and its justification before collecting the next comparison.

## Integer reference

Let `b` be source precision (16, 24 or 32), `S = 2^(b−1)` and `N` be frames per channel. Signed samples span `[−S, S−1]`. Widen before taking absolute value or squaring. Use original signed source units for the v1 report, including right-justified sign-extended 24-bit values. A 24-bit sample that was shifted into an S32 transfer slot must be divisible by 256 on conversion back. Reject malformed input.

For each channel count exact zero, `−S`, and `S−1` independently. With `M = max(abs(x))` and `E = sum(x²)`,

* `peak_abs = M`, `peak_dbfs = 20 log10(M / S)`.
* `rms_dbfs = 10 log10(E / (N × S²))`. Use a square-wave full-scale reference. A unit-amplitude sampled sine containing complete cycles has RMS near −3.010300 dBFS under this convention.
* If `E = 0`, return the explicit silence state and null dB values. Reject nonfinite intermediates. The positive limit is slightly below unit magnitude. Do not round a displayed dB result to decide whether a sample reached either endpoint.

A single signed 32-bit minimum squares to `2^62`. At 960000 stereo frames the worst combined sum is `8854437155380584775680000`, requiring 83 unsigned bits. The analyzer uses the following exact calculation separately for each channel. Both word sums would also fit for the combined stereo count.

```text
u = unsigned magnitude of a widened signed source sample
q = u × u
hi += q >> 32
lo += q & 0xffffffff
```

These are independent sums. Do **not** discard the extra bits of `lo`. The exact integer is `(hi << 32) + lo` in an arbitrary-precision oracle. Never perform that final left shift in a native 64-bit accumulator. Normalize the S32 total as `binary64(hi) × 2^−30 + binary64(lo) × 2^−62`, then divide by the channel count of frames for mean square. For b-bit input use the exponents `32−2(b−1)` and `−2(b−1)`. Check multiplication and counter bounds once at the input boundary and test every narrowing operation.

For up to 1920000 samples, `hi ≤ 2061584302080000` and `lo ≤ 8246337206400000`. Each fits both u64 and the exact integer range of binary64, below `9007199254740992`. Individual conversions and power-of-two scaling are exact. The final addition, division and logarithm can round. Reject or rederive the bounds before increasing duration or combining additional channels. Floating-point rendered streams need their own compensated or pairwise energy reference.

**Arithmetic check on 2027-01-01 UTC.** In an independent Python integer calculation the all-minimum, alternating-extrema and seeded mixed sequences each reconstructed the exact square total. The normalized binary64 sums agreed with direct rounded integer division in these cases. Reproduce without a device, file or external package.

```sh
python3 -B - <<'PY'
from itertools import chain, repeat
from random import Random
rng = Random(7)
n = 2 * 10 * 96000
for values in (repeat(-2**31, n),
               chain.from_iterable(repeat((-2**31, 2**31 - 1), n // 2)),
               (rng.randrange(-2**31, 2**31) for _ in range(n))):
    hi = lo = exact = 0
    for x in values:
        q = x*x
        hi += q >> 32
        lo += q & 0xffffffff
        exact += q
    assert (hi << 32) + lo == exact and max(hi, lo) < 2**53
    assert hi*2.0**-30 + lo*2.0**-62 == exact / 2**62
    print(hi, lo, exact)
PY
```

This validates the bound and a candidate decomposition on those inputs. No Blood implementation, latency or portability result follows. Compare a scalar reference with vectorized partial sums only after a working native test.

The v1 summary cannot establish the exact accumulator invariant. At 960000 S32 samples of `2^30`, changing one interior value to `2^30−1` leaves peaks and endpoint counts unchanged. The energy changes by `2147483647`, while the RMS change is about `8.43 × 10^−15` dB. Independently compare the exact integer results on synthetic inputs using a **non-shipping test executable** with the same production calculation. Return canonical, least-significant-first base-`2^32` limbs of E per channel. For the split implementation those limbs are `lo & 0xffffffff`, `(hi + (lo >> 32)) & 0xffffffff` and `(hi + (lo >> 32)) >> 32`. Check each against Python integers and reconstruct the sum. This exposes a stable mathematical result, independent of how a later implementation stores partial sums. Keep that entry point out of the public driver, installed files and private measurements.

## Golden cases

Use exact signed interleaved integers and explicit little-endian byte packing in the independent tests. Generate original synthetic data locally. Compare exact counts, magnitudes, labels, byte order, exit status and silent state. Require absolute dB error at most `0.000001` for finite v1 output and an independent high-precision reference. Retain full internal precision for comparisons.

| Case | Expected result |
| --- | --- |
| One silent frame | Both zero counts 1, endpoints 0, peak 0, both dB fields null |
| FL `[−S, 0]`, FR `[S−1, 0]` | Each has one zero. Negative full-scale count only on FL, positive only on FR. FL peak 0 dBFS and RMS −3.0102999566 dBFS. FR uses `(S−1)/S` |
| Constant half-scale | Peak and RMS both −6.0205999133 dBFS |
| One S32 LSB and 959999 zeros at 96 kHz | Peak about −186.638597312 dBFS, RMS about −246.461309642 dBFS. Finite and non-silent |
| `[−2147483648, −1, 0, 1, 2147483647]` | Exact square total `9223372032559808515` |
| Signed 24-bit endpoints | Raw magnitudes use scale 8388608. Verify both signs and reject wrong extension at the first and final frame |
| Adjacent large integers | Retain individual S32 values even where binary32 spacing is 128. Check dry bytes as well as summary values |

For a one-LSB input followed by silence at each rate, use `N = 10 × rate_hz` and `rms_dbfs = −20 log10(S) − 10 log10(N)`. At 96 kHz also test a constant S32 input for the full duration. Values 65535, 65536 and 65537 isolate the low, high and combined contributions. Expected RMS is −90.30913123636, −90.30899869919 and −90.30886616405 dBFS respectively. The low-word sum of squares for 65535 is 4123042776000000. A counter that discards its carry cannot pass.

Repeat the applicable cases at each rate, across 4095/4096/4097-frame inputs and a final one-frame tail. Test a short read, stale snapshot, no-follow failure and interrupted output. Generate expected answers independently of production coefficient generation and byte decoders.

## Peak estimation

Track the original sample peak and the per-channel reconstructed peak estimate as separate quantities. For a digital ceiling, require `max(unrounded sample dBFS, estimated dBTP + allowance_dB) ≤ ceiling` on the final output, with silence handled separately. The allowance includes reconstruction under-read and numerical error for a declared, independently qualified scope. Observing a maximum error on a sample set cannot establish a universal bound. Refuse a protective policy without sufficient evidence for that input class. A numerical estimate has a reconstruction-filter error and cannot guarantee the analog maximum. State the algorithm, passband, stopband, group delay and measured worst under-read. These are candidate integer factors reaching at least 192 kHz, informed by [BS.1770-6 Annex 2](https://www.itu.int/rec/R-REC-BS.1770-6-202612-I/en).

| Input Hz | Factor | Analysis Hz | 100 ms hop at input | 400 ms input frames | 3 s input frames |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 44100 | 8 | 352800 | 4410 | 17640 | 132300 |
| 48000 | 4 | 192000 | 4800 | 19200 | 144000 |
| 88200 | 4 | 352800 | 8820 | 35280 | 264600 |
| 96000 | 2 | 192000 | 9600 | 38400 | 288000 |

Use a documented finite interpolator with unit steady-state gain per phase. Retain ring state across all chunks, include endpoints, define zero extension on both sides of a finite file and flush the whole response. Do not count that padding toward loudness duration. Align reported time with the input including fractional group delay. Include the sample-grid phase in the evaluation. Test impulses at both ends, inverted polarities, long silence, DC, low-level tones, phase-offset near-Nyquist tones and a deliberately higher intersample peak. Compare every phase with direct convolution using the same taps and separately with a longer, higher-rate independent reference. State the valid band and exclude unqualified regions. Pass the applicable [EBU Tech 3341](https://tech.ebu.ch/docs/tech/tech3341.pdf) vectors and tolerances before any standards claim.

The [continuous reference and counterexamples](peak-budget.md#independent-continuous-model) bound an ideal sinc model for short synthetic vectors. The independent calculation includes extrema outside the first and last sample times. Its numerical width does not cover the finite filter’s reconstruction error. Keep the measured under-read and an unresolved threshold distinct from an approved allowance.

The [full-length ideal trial](ideal.md) replaces a quadratic sum with signed geometric recurrences on the half-frame grid. It checks the actual coefficients with integer and high-precision arithmetic, refines the result to 64 samples per frame and bounds both outside tails. The largest measured discrepancy from the finite estimator is on an artificial high-frequency stress case. Keep every interval tied to its own kernel, precision and file boundary.

## Loudness and range

1. Lock the exact edition and coefficients. For 48 kHz apply the two published K-weighting sections in order to each active channel. Use independently validated response-matched coefficients for 44.1 kHz. Never reuse the 48 kHz constants blindly. For 88.2 and 96 kHz, implement the high-quality measurement-only conversion to 48 kHz first. Compare the alternative high-rate low-pass and transformed sections from Attachment 2 to Annex 1 as a separate method. Render object-based input first. Acoustical playback never takes this measurement branch.
2. Use declared speaker identities. In a supported conventional 5.1 mapping, front left, front right and center have power weight 1, surrounds 1.41 and LFE is excluded from programme power. Measure LFE peaks separately. An ALSA slot name needs an explicit layout interpretation. Reject unknown layouts. The v1 analyzer accepts stereo only.
3. Sum channel-weighted mean-square energy. Convert to loudness with `−0.691 + 10 log10(power)`. Take complete 400 ms windows at 100 ms hops. Use the exact frame grid of the **measurement** rate. For every window ending at exclusive measurement index `e` with measurement rate `Fm`, require both aligned sample availability and `e × Fi ≤ N × Fm`, where `Fi` and `N` describe the original input. Check integer products before use. This applies to all gated and ungated windows, including range. At 96 kHz, 38399 input frames can produce 19200 aligned samples at 48 kHz, but the source is one frame short of 400 ms. Reject that window. A ten-second input has 97 complete integration blocks. Keep filter state across boundaries. Ignore incomplete final gating windows. No pre-gate silence padding or averaging of dB values.
4. Keep blocks strictly above −70 LKFS. Compute the relative threshold ten units below the loudness of that retained mean power. Average the original powers passing both strict gates, then convert. Test at, just above and just below each threshold. An empty set returns an unavailable reason. Use unrounded internally consistent values for gate decisions. If rounding can change membership, recompute with the agreed reference or mark the result unresolved.
5. Momentary and short-term use ungated 400 ms and 3 s windows. Report their observation times. For LRA follow [Tech 3342](https://tech.ebu.ch/docs/tech/tech3342.pdf) independently, using complete 3 s windows at 10 Hz, the −70 LUFS absolute and −20 LU relative gates and a 95th minus 10th percentile estimate. Pin the quantile estimator before comparing results. For short files label the result as a segment diagnostic. With insufficient windows or surviving energy return unavailable. Full programme claims require material and duration adequate to the method.

Use independent vectors for silence, too-short inputs, exact frame boundaries, a gated quiet section, two plateaus, LFE only, surround weighting and ultrasonic energy at high rates. Test the response after resampling along with the number of output frames. Do not claim an effect on hearing from an LUFS figure.

## Spectrum

For a selected channel and sample rate `F`, report window name, length `L`, transform length `K ≥ L`, hop, frame origin, detrending and zero padding. Reject a zero window sum or power. Require L ≥ 3 for the periodic Hann. Begin with this window and a reference direct DFT on small fixtures. Grid spacing is `F/K`. Equivalent noise bandwidth is `F × sum(w²) / sum(w)²`. Padding refines the grid without resolving closer tones.

For an isolated tone coherent over the unpadded L samples at an exact grid point, use `abs(X[k]) / sum(w)`, doubling only positive bins with a negative-frequency partner. Check that the window transform at twice the tone frequency is zero within the declared tolerance for a paired bin. Otherwise the negative-frequency lobe can affect the positive bin. Report amplitude as unresolved unless a separate estimator is qualified. For a power density estimate use `abs(X[k])² / (F × sum(w²))` with the corresponding one-sided power rule. Integrating density over bins multiplies by `F/K`. Compare to window-weighted time-domain power. DC and, only for even K, the Nyquist bin are unpaired. Average linear powers before taking logs. Define silence and partial-band edge conventions. Use frequency ratios relative to rate as well as absolute Hz. Distinguish low-frequency hum, leakage, aliasing and broad noise from hearing thresholds or a proposed EQ curve. Test DC, Nyquist, a coherent isolated bin away from DC, a half-bin tone, two tones, silence, crossed channels and known seeded noise.

A direct calculation with `L = K = 9` and a periodic Hann gives unit amplitude at bin 2 for both a unit sine and a unit cosine. At bin 4 the same formula gives 1.5 for the sine and 0.5 for the cosine. Mark that tone amplitude unresolved. The one-sided power accounting still applies. Include a padded bin that is incoherent over L and a window with zero sum as rejection tests.

For the [signed-file comparison](file-spectrum.md), a bin represents a cell extending halfway to each neighboring bin. Clip cells at DC and F/2 and retain all the power of an endpoint in its clipped cell. Take the exact integer overlap in units of 1/(2K) Hz before dividing by cell width. Adjacent intervals must recover the total even when a shared edge passes through a cell. Report an ignored tail and separate zero weight from silent covered input. Compare the direct and radix-2 results in linear units.

## Rate conversion

Treat rate conversion as an explicit finite transform. Model an input of N frames covering the half-open interval `[0,N/Fi)` at input rate Fi. Reduce `Fo/Fi` to coprime integers `P/Q`. The duration-aligned result contains `ceil(N × P / Q)` frames. Compute that count using checked integer arithmetic. For example, 17 input frames from 44100 to 48000 Hz yield 19 output frames. The reverse rate pair yields 16 for a fresh 17-frame input. Conversion from 96000 to 48000 Hz yields 9. An equal rate is an exact byte bypass. Do not estimate count from a rounded duration or expect consecutive outward crops to invert one another.

For a proposed odd-length symmetric interpolating FIR `h[0…2D]` at the virtual rate `Fi × P`, define the reference by zero insertion, convolution, then evaluation at `D + m × Q` for `0 ≤ m < ceil(N × P / Q)`. Equivalently,

```text
t = D + m × Q
y[m] = sum over k of x[k] × h[t − k × P]
```

Use zero outside each array. Filter coefficients must already include interpolation gain. Verify DC gain by phase. Keep a bounded ring and use a polyphase implementation with quotient and remainder from the exact time index. Never allocate the full virtual signal. Reset state per source and flush through the last declared output. Delay before alignment is `D/(Fi × P)` seconds. For example, D = 255 at 44100 Hz and 160/147 conversion is 17/470400 seconds, or 51/32 input frames and 85/49 output frames. Keep that delay exact. A symmetric filter needs future samples for an aligned output. Disclose the required lookahead. An impulse-tail experiment can keep the entire convolution on a separately defined grid. Label its additional samples. Never intermix these two policies.

* For conversion **to 48 kHz**, the rational ratios from 44.1, 88.2 and 96 kHz are 160/147, 80/147 and 1/2. Test every phase and both directions. Compare output and time origin against a direct high-precision reference with independent coefficient preparation. Include one-frame inputs, boundaries, prime lengths, DC away from edges, stereo impulse, multitone, chirp, above-output-Nyquist material and a full-length run for drift.
* Initially compare a windowed-sinc design with a longer reference using the same declared transition band. For the offline listening experiment propose a passband through 0.90 times the lower Nyquist frequency, ≤0.01 dB peak-to-peak ripple, ≤0.01 dB DC error per phase and ≥100 dB attenuation from the lower Nyquist frequency through the virtual stopband. Check actual image and fold levels using coherent tones as well as the response of the normalized kernel. Record transition, delay, tap count, bandwidth lost near the edge, worst phase, edge transients and computational cost. Revisit these targets explicitly if the experiment fails. A meter-specific conversion also has to pass its governing method.
* The same-coefficient scalar and polyphase references should agree within `1e−11` absolute error per normalized sample for bounded unity-scale stimuli under the declared test lengths. Independent design comparisons use frequency and time metrics, with their own reference uncertainty. Do not require two unrelated good filters to null pointwise.

On 2027-01-01 UTC a Python check compared the indexing formula to explicit zero insertion and convolution for all ordered pairs of the four proposed rates and lengths 1, 2, 17, 33 and 192. All 4439 output positions in 80 cases matched with integer test taps. A separate direct DFT check on odd and even Hann windows, both with and without padding, reproduced weighted time power within `2e−16` absolute in six cases. These arithmetic checks establish conventions. They give no filter quality or native execution result.

The [separate whole-band test](response.md) checks the actual phase-normalized finite coefficients without assuming perfect mirror symmetry. Bound distance to unity or zero on a slightly enlarged frequency grid, then extend across the band with the eight-point interpolation remainder and an explicit binary64 allowance. Keep phase gain, edge behavior and time-domain image tests independent. A narrow perturbed filter violates the stopband criterion even when every earlier sampled point passed.

## Static EQ and convolution

Start with a unity path, fixed attenuation and **one** static peaking section. Admit shelves, cascades and long FIRs only after separately measured cases. Define frequency in Hz, gain in dB, the cookbook Q convention, bandwidth where applicable and exact transfer direction. Require finite parameters, positive Q, center strictly between DC and Nyquist and a rate-specific tested domain. Start with cuts only. A boost or net loudness increase needs distinct policy and approval.

For a normalized denominator `1 + a1 z^−1 + a2 z^−2`, use the [cookbook](https://www.w3.org/TR/audio-eq-cookbook/) sign convention. Independently evaluate the complex response and the difference equation. One transposed direct form II section with old states s1 and s2 has

```text
y       = b0 × x + s1
next_s1 = b1 × x − a1 × y + s2
next_s2 = b2 × x − a2 × y
```

Store and evaluate binary64 first. Test both roots **after** rounding the realized coefficients. Require an explicit positive distance to the unit circle. Set and validate that margin together with maximum decay duration, amplitude, section count and state bounds before offering any parameter range. Reject unstable, nonfinite, poorly conditioned and unbounded combinations. Zero initial state is the finite-render convention. Report any truncated tail and the energy left. Do not interpolate coefficients or switch a running section. Repeated renders reset all state.

For FIRs, `max(abs(x)) × sum(abs(h))` bounds output magnitude. A cascade needs bounds after each stage, including during transients. For IIRs, include the infinite remainder with a proven convergent bound or reject the configuration. A maximum over a sampled frequency grid alone cannot protect transients. Test a phase-aligned worst-case sequence, a silence tail for residual state and a single full-scale impulse in each input. Compare interpolated frequency extrema, impulse, step, group delay away from nulls, crest factor and sample and reconstructed peaks. Separate electrical or acoustic validation from calculated response.

Begin convolution with a direct scalar implementation. Compare overlap-save or partitioned convolution only for a measured crossover in total work. For an M-tap FIR require a transform length at least `block + M − 1` for a single unpartitioned block convolution. Test hop indexing, normalization, leading overlap, final partial blocks and the full `N + M − 1` linear output. Verify latency and late tails for each partition. Retain coefficient provenance and raw input. No FFT library is authorized by this design.

The [finite comparison](convolution.md) uses original symmetric dyadic taps with an exact integer oracle. Multiply the K-point transform of each zero-padded block by the same filter transform. Use the opposite exponent and divide by K on inversion. For a block of L actual inputs, add only its first L+M−1 outputs at the original offset. Test the imaginary residual and unused padding. A response longer than the block may overlap more than one later block. Count block fill and group delay separately.

The [decay comparison](decay.md) uses the fixed quarter-rate peaking section. After the original 64-frame zero extension, evaluate the two following samples independently. A nonzero state can have a zero binary64 energy estimate if its squares are too small. Keep those cases separate from the first return to exactly zero state. Compare words using integer rounding at every operation and reject loss of even one subnormal output.

## Dynamics and normalization

Fixed attenuation, programme normalization, a compressor and a peak ceiling have separate controls. Start with an offline two-pass gain change. With a declared target and available integrated value, compute their difference in LU, constrain by allowed gain and post-chain peak margin, and measure the resulting output. If gates change, the target may not be reached. Show the achieved value. Silence, insufficient duration or an unmeasured ceiling precludes automatic normalization. Never apply playback metadata twice.

For a reproducible baseline use a feed-forward linked peak detector `p[n] = max(abs(L[n]), abs(R[n]))` and level `d = 20 log10(p)`. At zero use a target gain change of 0 dB and continue release. Choose threshold T, ratio R ≥ 1 and knee width W ≥ 0, all finite. With `a = d − T` and `c = 1/R − 1` the proposed static gain change in dB is

```text
W = 0                 c × max(0, a)
W > 0, a ≤ −W/2       0
W > 0, a ≥  W/2       c × a
otherwise             c × (a + W/2)² / (2W)
```

For the test parameters T = −20 dBFS, R = 4, W = 6 dB, levels −23, −20, −17 and −8 dBFS give static gain changes 0, −0.5625, −2.25 and −9 dB. These are test points. They carry no listening recommendation.

Initialize smoothed gain g at 0 dB. Use attack for a more negative target, release otherwise. For a positive time constant τ in seconds at F Hz set `α = exp(−1/(τ × F))` and `g[n] = α × g[n−1] + (1−α) × target[n]`. Make the zero-time case instantaneous. Apply `10^(g/20)` to both channels. This defines the time constant in the gain domain. A different detector, smoothing domain, sidechain filter, hold, adaptive law or makeup stage is a different method. Reject negative times. Compare constant, step, impulse, release to digital zero, asymmetric hard panning, silence followed by a burst and continuous bass. Measure envelope, gain reduction, pumping, harmonic and intermodulation products, sidebands, latency and center-image movement.

A compressor with attack cannot guarantee a ceiling. First test the exact maximum over the inclusive future window `[n,n+L]` with a clear tail rule and L frames of lookahead. The inclusive detector uses L + 1 values. A 5 ms test at 96 kHz has 480 frames of delay and 481 detector values. Compare a naive reference, an offline block prefix/suffix maximum, a monotonic deque and a bounded worst-case sliding aggregate. Include plateaus, strictly increasing and decreasing inputs, isolated peaks, tied maxima and an expiring maximum at a block boundary. Test the amount of work concentrated in one period. A fast detector alone supplies no envelope or post-reconstruction guarantee. Validate the final output after conversion and rounding and reject it on excess. Assess extra oversampling for nonlinear algorithms against a high-rate reference, with matched delay and gain.

## Quantization

Quantize once at an explicit integer boundary. For b-bit output, multiply normalized amplitude by `S = 2^(b−1)`. State ties-to-even rounding and validate **before** any integer cast. Refuse out-of-range values and report the affected stage. No implicit saturation, wrap, normalization or silent conversion is permitted.

* Identity in the original encoding preserves every byte, with zero dither and no random generator. Exact widening shifts by the precision difference only for an explicit precision change. Test both signed extrema. A 24-bit export in a 32-bit container must use the declared justification and sign extension.
* For an explicitly lossy final reduction, compare unshaped TPDF to undithered rounding. The proposed reference adds `U1 − U2` in target LSB units, where independent uniforms are on `[0,1)`. Use independent channel sequences and a repeatable seed for fixtures. Specify the generator, state, sequence order and reset behavior. Preserve the actual render for review. The dither can create nonzero output from silence. Make that outcome visible.
* Only for dithered lossy reduction, reserve a conservative 1.5 target LSB margin for dither and rounding on both sides, relative to the corresponding signed rail. Check realized samples and reconstructed peaks again. Test near-rail values, exact ties, monotonic ramps, a decaying sine, DC fractions, below-LSB signals and silence. Check mean error, noise power, channel correlation, spectrum and error dependence with predeclared confidence intervals over multiple seeds. Do not reseed on block boundaries. Noise shaping requires separate stability, overload and out-of-band energy tests.

## Correction, spatial processing and coding

These experiments follow the earlier checks. Use the [measurement protocol](measurement.md) for admission and evidence.

| Question | Reference and falsification |
| --- | --- |
| Does a headphone correction generalize? | Separate the measured chain response from the target in log magnitude. Fit only reproducible bands with a regularized, smooth, bounded filter. Use uncertainty weights, cap gain and filter Q, and exclude unresolved nulls. Compare dry, simple EQ and a more flexible fit on completely unseen seatings. Reject a win confined to training data, a larger channel disparity or a loss of peak margin. |
| Does a speaker crossover sum as intended? | Work with complex responses and impulse timing per path. Include sub level, phase, polarity, latency and the acoustic sum at several positions. Check the LFE feed separately from redirected bass. Keep the unresolved hardware crossover semantics as a stop condition. |
| Does spatial processing preserve direction? | Define source axes, coordinate units, receiver order, head reference, sample rate and per-ear delay. Test per-source unit impulses, interaural timing and level, front and rear, elevation, symmetry, mono compatibility, energy, headroom and measured delay. A renderer owns the spatial decision once. No double application of delay or gain metadata. |
| Does a lossless codec preserve the master? | Compare every decoded sample, valid bit, channel label and retained frame. Record stored bytes, overhead, seek behavior, throughput, working memory and invalid-input behavior. Mark optional gain metadata separately. |
| What does perceptual or generative coding trade? | Compare a single reference encode to a declared bitrate ladder and tandem transcodes. Align only known delay, pre-skip and padding. Report actual bytes including headers, codec settings, transport loss, added delay, decoded peaks, artifacts, computation and blinded results. Keep ordinary decoding, error concealment, bandwidth extension and learned generation in distinct groups. |
| Does capture processing preserve speech? | Start from an authorized clean reference with deterministic additive noise, echo, drift, clipping or short gaps, each tested separately. Keep test material independent of model selection. Check near-end preservation during double-talk, residual echo in far-end-only windows, noise modulation, convergence after a path change and failure on loss of a reference. Do not label invented samples as recovered originals. |

For [seeking and loss](seek.md), match the full and partial decode of a particular implementation before comparing with the original. Use only integer source positions and the specified pre-skip. Keep a removed page separate from an explicit missing-frame request. Require the exact request positions even when the replacement keeps time and checksum valid. Count changed frames outside the declared gap separately. A correct duration alone cannot prove sample agreement.

The [blind echo trial](overlap.md) uses one 128-frame block of context and no scoring labels during estimation. Compare the strongest and next strongest correlation over 32 delayed inputs. For a unique maximum C in absolute value require C² ≥ 120 times the microphone energy. Predict before adapting. A near signal proportional to the delayed input can satisfy this condition exactly. Report mistaken adaptation and distortion even if the residual is small.

## Portable implementation choices

Keep a serial, deterministic reference. Try flat interleaved integer scans, fixed-size channel accumulators, blocked or planar scratch for independent filters, fused non-allocating passes with compatible precision, and generic vector operations with explicit scalar tails. Preserve state across arbitrary short chunks. Compare coefficient precision, fused contraction, reduction order, overflow guards, denormal handling, branch costs, layout conversion and peak scratch under the same inputs. A faster candidate that changes a gate decision, byte contract, error reason or channel order fails.

Reserve a worker experiment for independent offline files, separable analysis or large filter partitions. Measure total process and worker CPU, startup, cache effects, queuing, synchronization, cancellation and idle behavior. Keep the device owner serial. Nested pools, blocking the stream on a helper, per-sample tasks, architecture-specific build flags and changes to system scheduling are outside this plan. The [performance gates](measurement.md#performance-and-latency) apply before changing a default.
