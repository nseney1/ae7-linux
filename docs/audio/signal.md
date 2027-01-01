# Samples, frequency and filtering

[Audio guide](README.md) · [Compression](codecs.md) · [Listening tests](listening.md#testing)

The first useful comparison keeps the original master, channel order, source rate and measured level fixed. This makes a rate conversion, filter change or codec the only moving part.

## Sampling

Hertz counts cycles per second. A frame contains one simultaneous sample from each channel. For a band-limited signal, components below half the sample rate can in principle be reconstructed. Real anti-alias filters need transition width. The theoretical limit says little about the response near that limit. See [Kester’s sampling tutorial](https://www.analog.com/media/en/training-seminars/tutorials/MT-002.pdf) and [Smith’s treatment of band-limited interpolation](https://www.dsprelated.com/freebooks/pasp/Windowed_Sinc_Interpolation.html).

| Frames per second | Nyquist limit | One second of stereo S16_LE |
| ---: | ---: | ---: |
| 44,100 | 22,050 Hz | 176,400 bytes |
| 48,000 | 24,000 Hz | 192,000 bytes |
| 88,200 | 44,100 Hz | 352,800 bytes |
| 96,000 | 48,000 Hz | 384,000 bytes |

An unfiltered 29 kHz sinusoid sampled at 48 kHz aliases to 19 kHz. Once folded, the sampled data alone cannot distinguish it from a genuine component there. A larger playback rate cannot undo the original aliasing.

The table describes data sizes. The CLI exercises these four rates on fixtures. Earlier tests on one Mint system configured 44.1, 48 and 96 kHz on selected paths. Keep 88.2 kHz, sustained transfer and the effective converter response separate until tested.

**Can listeners hear a difference?** [Meyer and Moran](https://aes.org/publications/elibrary-page/?id=14195) found no reliable detection of an inserted CD-standard conversion loop at the levels of their main listening comparison. [Reiss’s later meta-analysis](https://aes.org/publications/elibrary-page/?id=18296) found a small discrimination effect overall, stronger with training. The experiments had different questions and conditions. Neither isolates this card, headphone fit or master. Compare the same source through controlled paths and keep the simpler path when results remain inconclusive.

## Formats

Both `analyze pcm` and `pcm play` expect a finite **headerless stereo** stream, interleaved left then right. The rate, format and exact frame count come from the caller. Give them only independently identified raw audio. Renaming a WAV or compressed file cannot turn it into raw PCM. A matching file size alone cannot identify the contents.

| Source label | Signed little-endian representation | Hardware request for playback only |
| --- | --- | --- |
| `S16_LE` | Two bytes per sample | S16_LE |
| `S24_IN32_LE` | Signed 24-bit value in the low bits of a sign-extended four-byte word | Multiply by 256 in a wider integer, then use S32_LE |
| `S32_LE` | Full signed four-byte sample | S32_LE |

For example, source value −1 in the middle row has input bytes `ff ff ff ff` and playback bytes `00 ff ff ff`. The scale preserves its fraction of full scale. [Offline analysis](../testing.md#offline-analysis) uses the original integer units. If that is the only nonzero sample in the channel, its `peak_abs` is 1. The most negative 24-bit value has magnitude 8388608. A positive full-scale sample is 8388607.

Packed three-byte PCM and an ALSA `S24_LE` probe have distinct contracts. [ALSA’s PCM guide](https://www.alsa-project.org/alsa-doc/alsa-lib/pcm.html) distinguishes storage space from significant bits. A device can accept a 32-bit container while only some bits influence its analog output. A successful setup can establish the negotiated layout. Converter noise, distortion and effective resolution need measurements.

## Precision

In an unchanged reference path, preserve integer samples exactly. An IEEE binary32 float has 24 bits of significand precision, binary64 has 53. Converting integer 16,777,217 to binary32 with round-to-nearest-even yields 16,777,216. Scaling by a power of two before this conversion preserves that relative precision limit. All integer magnitudes through 16,777,216 fit exactly in binary32. Above that, the spacing between representable values grows.

For experimental processing, compare a double-precision reference with any lower-precision candidate, including quiet tails, repeated filters and near-full-scale sums. Record intermediate rounding and the final integer result. Test both signed extrema. The absolute value of the most negative signed sample needs a wider or unsigned representation. See [IEEE format precision](https://docs.oracle.com/cd/E19957-01/806-3568/ncg_math.html) and [examples of how evaluation order changes floating-point results](https://docs.nvidia.com/cuda/floating-point/index.html). The arithmetic applies across processors.

### Verifying an unchanged copy

Matching peak, level, modification time or length cannot establish that two files agree. Compare every byte, including the final sample, at the same precision, channel order and rate. The 2027-01-01 UTC project tests used a known stereo pattern and a temporary new file. They detected a last-word change with unchanged metadata, a swapped plan and interrupted writes. Only the test executable accepts that pattern and destination. The installed analyzer never saves PCM. See the [local cost and limits](../performance.md#private-dry-output).

## Dither

Rounding after gain or reducing word length can turn a quiet fade into a repeating error pattern. Suitable dither makes the error less signal-dependent at the cost of a higher noise floor. A useful offline comparison uses triangular dither formed by adding two independent uniform draws, each one destination quantization step wide and centered at zero.

Compare the original, plain rounding and dithered rounding on the same synthetic fade. Inspect error spectra, bias and correlation with the input. Use independent channel streams and a reproducible seed in tests. Allow room at both rails. Noise shaping moves error energy between bands and needs separate overload and stability tests. Keep the reference copy unchanged. Add dither once at an intentional final reduction in precision. Exact integer passthrough and 24-bit alignment require no dither.

See [Lipshitz, Wannamaker and Vanderkooy](https://aes.org/publications/elibrary-page/?id=5575), [Stuart and Wilson’s analysis of repeated dither costs](https://aes.org/publications/elibrary/elibrary-page/?id=6799) and the [AES glossary entries on dither and TPDF](https://aes.org/resources/par/).

## Conversion

For 44.1 to 48 kHz the exact rational ratio is 160/147. A polyphase converter computes the required phases of a low-pass filter without computing every intermediate zero-stuffed output. Specify passband ripple, stopband attenuation, latency, alignment, boundary padding and final frame count. Streaming converters must retain filter history and fractional phase across short blocks. Compare whole input with partitions ending one sample before and after phase boundaries.

A few measured frequencies can miss a narrow peak between them. In a [generated filter comparison](../performance.md#checking-the-converter-response), adding one such peak changed the worst stopband level to about −82.83 dB. The previous spot checks still gave about −140.82 dB. The new comparison bounds the gaps between grid points subject to explicit numerical assumptions. This says nothing about the response of a physical output. File analysis leaves the supplied rate unchanged.

[SciPy’s resampling documentation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.resample_poly.html) illustrates an offline centered filter with boundary assumptions. A live causal implementation must account for its delay. Verify the first transient, the last tail, DC level, narrow tones near the passband edge and rejected out-of-band components. If a source clock drifts relative to an independent sink, a fixed ratio alone cannot maintain buffer occupancy indefinitely. A drift controller needs bounded changes and explicit qualification.

## Reading a spectrum

For a selected channel, specify the sample rate, window, transform length, spacing between windows and any discarded tail. Zero padding gives a finer frequency grid. The observation length and window still limit what you can resolve.

The project's synthetic experiment averages **linear power** across complete Hann windows. Integrating a one-sided power density over the bins gives window-weighted power. DC and the Nyquist bin of an even transform each occur only once. For a band edge partway through a bin, the experiment counts the fraction of the bin's interval inside the band. Splitting a bin this way cannot locate a tone within it.

A zero reading needs context. The periodic Hann gives the first sample zero weight. A lone impulse there can leave zero weighted power in a non-silent channel. A final partial hop can also contain nonzero samples. The generated file experiment reports both the unused tail length and whether the covered signal vanished at the window zeros. It returns one selected band and the total in squared full-scale units. It saves no detailed spectrum.

Estimating the amplitude of an isolated tone requires a separate check. In a nine-sample periodic Hann window the highest positive bin can give different apparent amplitudes for a unit sine and cosine. The negative-frequency image overlaps it. The experiment withholds that result. A spectrum of a digital file also cannot measure the response of a headphone. The installed [analyzer](../commands.md#offline-analysis) reports per-channel sample statistics.

## Filters

A peaking EQ changes a band around a center frequency. Gain controls the amount. Bandwidth or the quality factor Q controls the width under the chosen definition. Shelves adjust a broad high or low region. Verify the implementation’s Q convention and compute coefficients at the active sample rate. The [W3C Audio EQ Cookbook](https://www.w3.org/TR/audio-eq-cookbook/) documents common formulas.

* For a few parametric bands, compare cascaded second-order IIR sections against a high-precision reference. Check poles, section order, peak gain and state across updates. [SciPy’s filter example](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.sosfilt.html) shows a numerical failure in a single high-order representation.
* A [symmetric FIR](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.firwin.html) with N taps has group delay `(N − 1) / 2` samples in its passband. At 48 kHz, 513 taps add about 5.33 ms. Account for [block processing](engineering.md#convolution) separately. [Smith’s linear-phase explanation](https://www.dsprelated.com/freebooks/filters/Filters_Preserving_Phase.html) gives the derivation.
* An offline forward and reverse pass uses future samples and changes the magnitude response. Qualify it separately from a single live pass. Check transient energy before and after an impulse as well as steady gain.

An impulse on the last frame of a file makes the tail easy to check. A 513-tap causal filter can still produce 512 more frames. With overlap-add, pad each input block enough to prevent the end of the response wrapping around to the beginning. Sum every contribution at the block's original position. A [generated comparison](../performance.md#full-convolution) checked the complete result against integers. It supplies no headphone setting or export operation.

A filter can still return a tiny nonzero sample when its remaining energy rounds to zero. An [offline comparison](../performance.md#filter-decay) checked the next two samples in addition to the energy estimate. This is an arithmetic distinction. It gives no listening threshold or setting for a particular headphone.

## Distortion

Linear filters can change waveform peaks. Nonlinear operations such as clipping can also generate harmonics above the current Nyquist limit. Compare oversampling with proper filtering around the nonlinear stage against a higher-rate reference. Test residual aliases, delay, noise and CPU at the final output rate. [Parker, Zavalishin and Le Bivic](https://dafx.de/paper-archive/2016/dafxpapers/20-DAFx-16_paper_41-PN.pdf) investigate continuous-time convolution for nonlinear waveshaping. [Carson and colleagues](https://arxiv.org/abs/2501.18470) compare resampling designs around rate-dependent neural effects. Those are specialized cases. A transparent PCM reference needs neither stage.

For a future physical test, a [swept-sine measurement](https://aes.org/publications/elibrary-page/?id=10211) can help separate the impulse response and harmonic distortion under approximately time-invariant conditions. Record stimulus level, test load, bandwidth, analyzer floor, noise and repeatability. A compressor changing gain during a sweep violates the simple fixed-response assumption. Use [dedicated dynamics tests](dynamics.md#compression) for it.
