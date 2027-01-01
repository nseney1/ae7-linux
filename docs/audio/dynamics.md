# Levels, loudness and dynamics

[Audio guide](README.md) · [File compression](codecs.md) · [Headphone comparisons](listening.md)

A quiet passage, a low mixer setting, a small digital peak and low sound pressure describe different things. Identify the quantity before choosing a remedy.

## Levels

| Quantity | Reference | What it can tell you |
| --- | --- | --- |
| Mixer dB | Driver’s scale for one control and channel | Gain or attenuation reported for that control |
| Peak dBFS | Largest absolute sample relative to digital full scale | Sample headroom at one point in a chain |
| RMS | Square root of mean squared amplitude over a stated interval | Signal energy as an equivalent amplitude, under a declared scale |
| LUFS or LKFS | Weighted programme loudness relative to full scale | Loudness under a specified algorithm, channel map and duration |
| dBTP | Estimated peak between and at sample instants relative to full scale | Estimated reconstruction headroom |
| dB SPL | Acoustic pressure relative to a physical reference | Sound level at a calibrated measurement point, with stated weighting and duration |

Use `ae7 status --levels` to inspect the first row. [ALSA](https://www.alsa-project.org/alsa-doc/alsa-lib/group___control.html) can convert raw controls when the driver supplies suitable metadata. On one AE-7, raw 99 meant 0 dB on Master and +9 dB on Front. Never derive acoustic level by adding the two. A missing scale stays unknown.

Use [`ae7 analyze pcm`](../commands.md#offline-analysis) for the sample peak and RMS of a local file. Both channels use the magnitude of the most negative integer the format can represent as full scale. For a peak fraction x greater than zero, peak dBFS is `20 log10(x)`. A constant half-scale signal gives about −6.02 dBFS for both peak and RMS. One negative full-scale sample followed by one zero gives 0 dBFS peak and about −3.01 dBFS RMS.

If every sample in a channel is zero, its state is `silence` and both dB fields are `null`. Read the signed endpoint counts directly. The positive endpoint falls slightly below unit magnitude and its dB value can round to zero. An endpoint count alone cannot establish analog clipping. The file summary includes neither reconstructed peaks nor programme loudness.

## Loudness

[ITU-R BS.1770-6, December 2026](https://www.itu.int/rec/R-REC-BS.1770-6-202612-I/en) defines a measurement algorithm. The basic multichannel path filters each channel with K-weighting, computes mean-square energy, weights channels and excludes LFE from the loudness sum. Exclude LFE only where specified. Still inspect its peaks and physical output.

For integrated loudness use complete 400 ms blocks with 75% overlap. Gate first at −70 LKFS, then 10 dB below the first gated result while retaining the absolute gate. Ten seconds contain at most 97 complete blocks. Report insufficient duration or no qualifying blocks explicitly. An arbitrary numerical result for silence can lead to an unsafe gain request.

[EBU Tech 3341](https://tech.ebu.ch/docs/tech/tech3341.pdf) defines momentary (0.4 s), short-term (3 s) and integrated readings. [Tech 3342](https://tech.ebu.ch/docs/tech/tech3342.pdf) defines Loudness Range using a separate distribution of gated short-term readings. The 2023 edition of Tech 3341 requires a meter in EBU Mode to indicate that range is unstable for the first 60 seconds. That includes every excerpt within the ten-second file limit here. Do not use one-second identification tones to characterize programme dynamics.

At 44.1 kHz, use rate-appropriate weighting coefficients. For rates above 48 kHz, Attachment 2 to Annex 1 of BS.1770-6 describes two approaches. A measurement branch may use a high-quality conversion to 48 kHz or lower, or combine the specified low-pass response with K-weighting transformed for the higher rate. Keep the original playback samples untouched. Record the method when comparing meters. Check the actual revision behind each tool.

**Why the method matters.** On 2027-01-01 UTC, two offline experiments measured the same generated half-second 96 kHz signal. The final 400 ms readings differed by less than 0.001 LU for a 1 kHz cosine and by about 13 LU at 23 kHz. The resampler was already attenuating the higher tone. The filter on the original clock had a different transition band. These narrowband probes say nothing about audibility or this headphone. The source tree records both methods and their limits in `docs/specs/audio-quality/meter-comparison.md`.

## True peak

Reconstruction between adjacent samples can exceed the largest stored value. Annex 2 of [BS.1770-6](https://www.itu.int/rec/R-REC-BS.1770-6-202612-I/en) describes an oversampled estimate. A practical power-of-two test matrix reaching at least 192 kHz internally is 8× at 44.1, 4× at 48, 4× at 88.2 and 2× at 96 kHz. These are possible analysis factors. They specify no preferred playback rate.

Validate the interpolation filter, gain compensation, boundary history and final tail with independent test signals. Check every output after the final gain, mix, conversion or lossy decode. A finite estimator has uncertainty. No digital meter establishes the analog amplifier’s limit or safe hearing level.

For example, consider two adjacent S16 samples of 16384 surrounded by zeros. The stored peak is 0.5 of full scale. Ideal sinc interpolation gives 2/π, about 0.636620, halfway between them. A short experimental filter gave about 0.634098 on this example. Even rounding 16383.5 to 16384 in the last step can take that ideal peak across a proposed limit of 0.636610. These fractions illustrate a calculation. They give no listening recommendation or general safety margin.

The input length can matter too. Reflect a sequence of alternating positive and negative samples about the middle of a file. All the terms in the ideal sinc sum reinforce each other halfway between the central samples. On a generated ten-second, 96 kHz example the largest stored magnitude was just under full scale. The ideal peak was about 9.578 times that magnitude. The experimental 2× filter gave about 2.366. The [source comparison](../performance.md#reconstruction-cost) checks the arithmetic. This deliberately extreme pattern does not predict a headphone response or set a recommended gain. The file analyzer still reports sample values only.

In one [in-memory test](../performance.md#in-memory-rendering) on 2027-01-01 UTC, the right channel of a generated stereo signal peaked at 0.176910 after the final rounding step and at 0.182368 on a finite reconstruction grid. The test rechecked the original words even when changing one bit made no difference to the reduced-precision result. Any change to the original, settings or output invalidates that comparison. No processed file or live command is available.

## Normalization

Static normalization applies a common gain. Relative dynamics are preserved while the path stays linear and has headroom. Album normalization uses one gain across tracks to retain intentional contrasts. Track normalization can change the balance between tracks. [EBU R 128](https://tech.ebu.ch/publications/r128) uses −23 LUFS in a broadcast context. It sets no listening level for headphones.

**Worked example for analysis only.** An excerpt measures −30 LUFS with a peak of −2 dBTP. Trying to reach −23 LUFS would request +7 dB. The projected true peak is +5 dBTP. Stop and report the conflict. A lower target, an explicit smaller gain and deliberate limiting are different user decisions. Do not apply a boost or silently enable another processor. Re-measure the delivered result because gating, coding and nonlinear stages can change it.

A [two-pass test](../performance.md#two-pass-comparison) in the source tree used a deliberately low numerical target to exercise the gate. Five of fourteen blocks remained above the thresholds after rounding. A request for −68 LKFS gave −65.476 LKFS. Two final frames beyond the last complete loudness block in another test exceeded a proposed reconstructed peak limit. Check the entire result even when the integrated reading covers only complete windows. These are generated signals and experimental measurements.

## Compression

A downward compressor reduces gain above a threshold. In an ideal hard-knee steady state with threshold −18 dBFS and ratio 4 to 1, a signal at −6 dBFS is 12 dB above threshold. The expected output before makeup gain is −15 dBFS, a reduction of 9 dB. A real detector takes time to respond.

* A peak detector reacts to short events. An energy detector depends on its averaging window. Specify how channels are linked so that a left-channel transient cannot unintentionally shift a centered voice.
* Attack shapes the onset of gain reduction. Release shapes recovery. A softer knee spreads the transition. Compare speech consonants, breathing, transient punch and background pumping.
* Multiband processing adds crossover and recombination behavior. Measure the summed response, phase and latency with all bands neutral before changing one band.

[Giannoulis, Massberg and Reiss](https://aes.org/publications/elibrary-page/?id=16354) compare compressor designs. The driver’s Smart Volume labels do not identify any particular detector or transfer curve. Evaluate a card setting with stepped levels and bursts before drawing that conclusion.

On 2027-01-01 UTC a synthetic test applied one changing multiplier to both channels. A 50 Hz signal on the left caused 900 and 1100 Hz sidebands around a quieter 1000 Hz tone on the right. Both channels received the same gain at each instant. That still changed the quieter signal. A separate test of an instantaneous curve produced a 600 Hz component from a 15800 Hz tone sampled at 48 kHz. Evaluating the analytic stimulus more densely reduced that component by different amounts. Neither test evaluates a listener or an AE-7 processor.

## Lookahead

At 96 kHz, seeing 5 ms ahead means delaying by 480 frames and checking 481 values including the current frame. In one [offline comparison](../performance.md#lookahead-cost) the method with the fewest comparisons on a descending burst still required up to 480 in one update. The bounded method needed at most four per update at higher total cost. Both agreed on every maximum. Neither calculation determines how to change gain or what happens between samples.

## Limiting

A limiter aims to bound peaks. A lookahead design delays the audio so that its gain envelope can respond in advance, as in [FFmpeg’s alimiter](https://ffmpeg.org/ffmpeg-filters.html). Check first and last peaks, adjacent peaks, rapid gain changes, left/right balance, recovery to silence and the reconstructed output. Avoid automatic makeup gain. Compare against the unprocessed signal at matched playback level.

A [multichannel mixer-limiter study](https://arxiv.org/abs/2507.06769) jointly optimizes gains under sample-mixture constraints. This is a research option with solver and timing costs. A sample constraint alone leaves reconstruction peaks untested. Compare it with a simpler linked design only after establishing [bounded processing and cancellation](engineering.md#arithmetic).
