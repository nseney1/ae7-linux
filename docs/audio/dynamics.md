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

For a sample magnitude fraction x greater than zero, peak dBFS is `20 log10(x)`. Half scale gives about −6.02 dBFS. Report a silent channel as silence. Keep sample peaks, the sign of rail hits and possible intersample peaks distinct. The current meter reports peak magnitudes and counts exact full-scale and zero samples per slot. A rail count by itself cannot establish analog clipping.

## Loudness

[ITU-R BS.1770-6, December 2026](https://www.itu.int/rec/R-REC-BS.1770-6-202612-I/en) defines a measurement algorithm. The basic multichannel path filters each channel with K-weighting, computes mean-square energy, weights channels and excludes LFE from the loudness sum. Exclude LFE only where specified. Still inspect its peaks and physical output.

For integrated loudness use complete 400 ms blocks with 75% overlap. Gate first at −70 LKFS, then 10 dB below the first gated result while retaining the absolute gate. Ten seconds contain at most 97 complete blocks. Report insufficient duration or no qualifying blocks explicitly. An arbitrary numerical result for silence can lead to an unsafe gain request.

[EBU Tech 3341](https://tech.ebu.ch/docs/tech/tech3341.pdf) defines momentary (0.4 s), short-term (3 s) and integrated readings. [Tech 3342](https://tech.ebu.ch/docs/tech/tech3342.pdf) defines Loudness Range using a separate distribution of gated short-term readings. Very short excerpts and silence can mislead this statistic. Do not use one-second identification tones to characterize programme dynamics.

At 44.1 kHz, use rate-appropriate weighting coefficients. For rates above 48 kHz, Attachment 2 to Annex 1 of BS.1770-6 describes two approaches. A measurement branch may use a high-quality conversion to 48 kHz or lower, or combine the specified low-pass response with K-weighting transformed for the higher rate. Keep the original playback samples untouched. Record the method when comparing meters. Check the actual revision behind each tool.

## True peak

Reconstruction between adjacent samples can exceed the largest stored value. Annex 2 of [BS.1770-6](https://www.itu.int/rec/R-REC-BS.1770-6-202612-I/en) describes an oversampled estimate. A practical power-of-two test matrix reaching at least 192 kHz internally is 8× at 44.1, 4× at 48, 4× at 88.2 and 2× at 96 kHz. These are possible analysis factors. They specify no preferred playback rate.

Validate the interpolation filter, gain compensation, boundary history and final tail with independent test signals. Check every output after the final gain, mix, conversion or lossy decode. A finite estimator has uncertainty. No digital meter establishes the analog amplifier’s limit or safe hearing level.

## Normalization

Static normalization applies a common gain. Relative dynamics are preserved while the path stays linear and has headroom. Album normalization uses one gain across tracks to retain intentional contrasts. Track normalization can change the balance between tracks. [EBU R 128](https://tech.ebu.ch/publications/r128) uses −23 LUFS in a broadcast context. It sets no listening level for headphones.

**Worked example for analysis only.** An excerpt measures −30 LUFS with a peak of −2 dBTP. Trying to reach −23 LUFS would request +7 dB. The projected true peak is +5 dBTP. Stop and report the conflict. A lower target, an explicit smaller gain and deliberate limiting are different user decisions. Do not apply a boost or silently enable another processor. Re-measure the delivered result because gating, coding and nonlinear stages can change it.

## Compression

A downward compressor reduces gain above a threshold. In an ideal hard-knee steady state with threshold −18 dBFS and ratio 4 to 1, a signal at −6 dBFS is 12 dB above threshold. The expected output before makeup gain is −15 dBFS, a reduction of 9 dB. A real detector takes time to respond.

* A peak detector reacts to short events. An energy detector depends on its averaging window. Specify how channels are linked so that a left-channel transient cannot unintentionally shift a centered voice.
* Attack shapes the onset of gain reduction. Release shapes recovery. A softer knee spreads the transition. Compare speech consonants, breathing, transient punch and background pumping.
* Multiband processing adds crossover and recombination behavior. Measure the summed response, phase and latency with all bands neutral before changing one band.

[Giannoulis, Massberg and Reiss](https://aes.org/publications/elibrary-page/?id=16354) compare compressor designs. The driver’s Smart Volume labels do not identify any particular detector or transfer curve. Evaluate a card setting with stepped levels and bursts before drawing that conclusion.

## Limiting

A limiter aims to bound peaks. A lookahead design delays the audio so that its gain envelope can respond in advance, as in [FFmpeg’s alimiter](https://ffmpeg.org/ffmpeg-filters.html). Check first and last peaks, adjacent peaks, rapid gain changes, left/right balance, recovery to silence and the reconstructed output. Avoid automatic makeup gain. Compare against the unprocessed signal at matched playback level.

A [multichannel mixer-limiter study](https://arxiv.org/abs/2507.06769) jointly optimizes gains under sample-mixture constraints. This is a research option with solver and timing costs. A sample constraint alone leaves reconstruction peaks untested. Compare it with a simpler linked design only after establishing [bounded processing and cancellation](engineering.md#arithmetic).
