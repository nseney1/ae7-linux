# Headphones, speakers and listening tests

[Audio guide](README.md) · [Gain](dynamics.md#levels) · [Reporting](evidence.md#reporting)

## Headphones

The project’s reference equipment is the [original Beyerdynamic DT 1990 PRO, 250 Ω](https://api.beyerdynamic.de/amfile/file/download/file/986/) with Dekoni Audio Elite Velour pads. The [MKII is rated at 30 Ω](https://global.beyerdynamic.com/p/dt-1990-pro-mk-2). The original manual discusses two factory pad types. Measurements or settings for either factory pad require a fresh check with the fitted aftermarket pads.

A read-only preview for the preferred socket is

```sh
ae7 pcm reference sb1521-3.5 manual
```

Inspect the connector, manual versus automatic selection, active and return levels, mute and actual gain label. The tool cannot read the module knob. [Creative’s diagram](https://files.creative.com/manualdn/Manuals/TSD/14188/7g41NgsIQX/SB%20AE-7%20-%20Quick%20Start%20Guide.pdf) identifies the inner 3.5 mm headphone socket and the separate microphone lead. A shared driver route cannot identify which socket is connected.

For an approved comparison, verify low levels and the inactive path before listening. Compare the card headphone output, then each module output one at a time. Keep the other headphone sockets empty. Use a suitable representative load and calibrated analyzer first. Record left and right response, balance across knob travel, clipping margin, noise, distortion plus noise, leakage and repeatability. The project proposes matching both channels at 1 kHz within 0.1 dB where instrument uncertainty permits. A match at one frequency cannot establish matching loudness across a broad response change.

Electrical measurement at the jack leaves pad and ear coupling unmeasured. Record pad model, wear, placement and seal. Reseat the headphones several times on the same fixture, retaining each channel’s spread. [The HeRMeS measurement study](https://aes.org/publications/elibrary-page/?id=22931) examines placement and clamping variability. A single narrow dip that moves with placement is a poor target for correction.

## Equalization

**For the card EQ, characterize the controls before choosing a curve.** The CLI exposes raw driver values. Band number 4 has no universal center frequency. The stored preset, individual bands and effective filter can diverge. A Flat label says little about the rest of the processing chain. Disabling OutFX leaves Creative Direct Mode unverified.

1. Establish a measured reference, then change one band at a time and repeat the baseline. Keep stimulus, load, route and level fixed.
2. Estimate center, gain, bandwidth and interactions from the change in response. Check left and right separately. Compare the physical response after restoration as well as the control readback.
3. Prefer a broad, repeatable correction when differences exceed measurement spread. Test cuts first. Allow room for overlapping bands, phase changes and new peaks. Do not boost a deep cancellation or load a profile that raises hardware gain.
4. Keep any personal preference curve separate from the measurements. Preserve an unaltered reference for future comparisons.

[A stereo and spatial comparison](https://aes.org/publications/elibrary-page/?id=21564) found different preferred responses for the tested content. [A 2026 adaptive listening study](https://aes.org/publications/elibrary/elibrary-page/?id=23157) combined listeners’ choices with model-predicted attributes. Neither establishes a target for the DT 1990 PRO with Elite Velour pads. [Hilgemann and Jax](https://www.iks.rwth-aachen.de/fileadmin/publications/hilgemann26a.pdf) study a lower-cost IIR approximation to a hear-through filter. Their result is relevant to filter design and requires separate evidence for open-back headphones.

**Keep both ears in each test.** On invented responses a correction reduced the average squared error from 0.871 to 0.171 dB² across three unseen placements. Yet one ear got worse by 0.832 dB². The [seating experiment](../performance.md#seating-experiment) rejected it. In a separate test, more uncertainty erased an apparent benefit. Record the spread and check each ear even if the average looks promising.

## Spatial

Start by identifying who already rendered the mix. A binaural game can include directional filtering in its stereo output. Adding a second renderer changes the timing, spectrum and level differences between ears. The CLI comparison declares `none`, `external` or `card`. It cannot inspect the game engine. Change one renderer at a time and preserve a stereo reference.

* [Stereo crossfeed](https://ffmpeg.org/ffmpeg-filters.html) blends information between the channels, for example to reduce extreme left/right separation. Test hard-panned sources, centered speech and bass level.
* A head-related transfer function describes how sound from a direction reaches each ear. A binaural renderer filters each virtual source with a pair of responses. Generic data can miss an individual’s front/back or elevation cues.
* [SOFA](https://www.sofaconventions.org/mediawiki/index.php/Main_Page) stores spatial acoustic data. Its [SimpleFreeFieldHRIR convention](https://www.sofaconventions.org/mediawiki/index.php/SimpleFreeFieldHRIR) carries source positions, sample rate and additional delays in samples. Validate coordinates, ear order, units, delays, equalization and usage rights before importing any responses. A format specification grants no rights to a particular dataset.

Compare localization errors, front/back reversals, tonal balance, apparent distance, speech clarity, delay and fatigue separately. [A December 2026 Open Binaural Renderer preprint](https://arxiv.org/abs/2612.06005) evaluates several perceptual attributes across listening stages. This is a useful design reference. It makes no claim about the AE-7 renderer, virtual 7.1 or vendor parity.

## Speakers

Discrete analog 5.1 requires independent channel mapping. `ae7 pcm speaker 5.1 RL` previews a rear-left trial. A reported slot order and an actual loudspeaker position are separate observations. During approved tests verify one connector at a time, with adjacent channels silent. Check front left and right, rear left and right, center and LFE.

The LFE channel carries programme content. Bass management can also route low frequencies from the main channels to a subwoofer. Test LFE separately. Measure below, around and above the crossover on mains alone, sub alone, then the sum. A dip near crossover can reflect level, phase, polarity, room geometry or delay. Check all of them before changing EQ. A raw slider value cannot establish a frequency. The project has observed separate crossover caches and lacks a verified speaker distance control.

In one generated comparison, reversing the sub path and delaying it by 300 frames at 48 kHz produced the same deep dip at 80 Hz. At 160 Hz the delayed sum returned to unity. Another trial showed that five half-scale main signals redirected together with half-scale LFE can overload the combined output. These tests illustrate why a single tone and individual input levels are insufficient. They provide no setting for an actual crossover.

Measure several listening positions. [Welti and Devantier](https://aes.org/publications/elibrary-page/?id=13680) document differences between seats at low frequencies. [Fielder](https://aes.org/publications/elibrary/elibrary-page/?id=9835) describes limits of equalization in the presence of interference. Compare placement and delay before boosting a null. Check that a gain at one seat does not make another seat materially worse.

## Testing

The comparison method depends on the question.

| Question | Useful method | Record |
| --- | --- | --- |
| Can I hear a small impairment? | Randomized blind comparisons with a hidden reference, informed by [ITU-R BS.1116-3](https://www.itu.int/rec/R-REC-BS.1116-3-201502-I/en) | Repetitions, uncertainty, order and listener training |
| How do several clearly different encoders compare? | A controlled multi-stimulus test with a hidden reference and anchors, as in [ITU-R BS.1534-3](https://www.itu.int/rec/R-REC-BS.1534-3-201510-I/en) | Scores, selection criteria and anchor design |
| Which setting do I prefer? | Matched playback levels, concealed labels, varied programme material | Preference by excerpt, comfort and repeatability |
| What changed electrically? | Calibrated response, noise and delay measurements under load | Fixture limits, settings, trial spread and return to baseline |

Define success, level matching, exclusions, trial count and a meaningful difference before running a test. Use only material you have the right to use. Give listeners breaks and stop on discomfort. Repeat the original setting after each comparison. Report uncertain results as inconclusive. A preference can be valuable even if the preferred path is less accurate. A personal comparison does not establish formal compliance with a listening-test standard.
