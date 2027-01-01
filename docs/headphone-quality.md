# Headphone quality on the AE-7 and SB1521

**Equipment record, 2026-12-31.** The owner identified the Beyerdynamic DT 1990 Pro Open Studio Reference Headphones 250 Ohm bundle with **Dekoni Audio Elite Velour** pads, used through the SB1521's inner 3.5 mm socket. The owner separately confirmed the physical **DT 1990 PRO 250 Ω** markings and that these are the fitted pads. The [DT 1990 Pro MKII](https://global.beyerdynamic.com/p/dt-1990-pro-mk-2) is a different 30 Ω design. Pad wear, fit and seal still need inspection before acoustic comparisons. No measurement of this combination is available yet.

**Recommendation.** Keep the [native ALSA design](design.md). Add one milestone before expanding DSP presets. Establish a repeatable headphone reference with known gain, measured output levels and a documented signal path. Compare music, gaming and monitoring settings against it. The [compatibility matrix](compatibility.md) remains the record of demonstrated support.

### Repeat the fit before choosing EQ

[Dekoni’s own DT1990 comparison](https://dekoniaudio.com/blogs/blogs/beyerdynamic-dt1990-measurements) includes Elite Velour on its fixture. It cannot predict the response at a particular ear. The [HeRMeS placement study](https://aes.org/publications/elibrary-page/?id=22931) examines the effects of repositioning and clamping force on headphone measurements. Treat a narrow peak that moves with fit as uncertain.

For a future calibrated test, record pad condition, left and right placement, headband position and fixture. Reseat independently between sweeps and show the spread for each ear. Reserve new placements for verification. Reject a correction that improves only the measurements used to fit it. Compare any remaining candidates at matched level with the uncorrected reference. No correction, gain increase or automatic EQ follows from the bundle name.

The [synthetic comparisons](audio/listening.md#equalization) on 2027-01-01 UTC used invented responses. An apparent average improvement hid a loss in one ear. A separate integer filter test lowered the largest stereo peak while raising the reconstructed peak on the quieter side. Check each ear and each final output separately. These tests provide no measured response or preset for this pair.

## What changes the plan

### 1. Check gain and processing before sample rate

At the initial review, read-only inspection on this Mint system found Speakers selected, auto detection off and Low headphone gain stored. Both Master and Front were unmuted at their maximum raw settings. The previous [successful listening test](compatibility.md#operator-result) used lower settings. This review did not switch outputs or play audio.

| Control | During the listening pass | During this review | Driver scale |
| --- | --- | --- | --- |
| Master playback | 85 (−14 dB) | 99 (0 dB) | −99 to 0 dB |
| Front playback, both channels | 90 (0 dB) | 99 (+9 dB) | −90 to +9 dB |
| Headphone gain | Low | Low | Separate amplifier setting |

Later in the implementation session, a separate read-only snapshot showed Master 73 (−26.00 dB), Front 90 on both channels (0.00 dB), Low gain and OutFX enabled. The new reference was exercised on fixtures only. Always read the current controls again.

The raw values came from the public CLI. A separate read-only libasound query used [the control dB conversion API](https://www.alsa-project.org/alsa-doc/alsa-lib/group___control.html) on the verified numeric card. The [virtual master adjusts its followers](https://github.com/torvalds/linux/blob/v7.0/sound/core/vmaster.c#L143-L174), and CA0132 has a [DSP gain table](https://github.com/torvalds/linux/blob/v7.0/sound/hda/codecs/ca0132.c#L4069-L4096) and [playback gain setter](https://github.com/torvalds/linux/blob/v7.0/sound/hda/codecs/ca0132.c#L6391-L6418). Treat +9 dB as a headroom concern. These readings cannot establish clipping, output voltage or sound pressure. The module knob can reduce listening level without fixing any upstream overload.

For an approved reference test, stop other playback, lower the source and module, keep headphones off the ears during switching, and start with Low gain. Use the Front control's **runtime 0 dB point** as a candidate ceiling, with Master initially attenuated. Keep the user-created PCM control out of the write plan. The existing `route volume` command targets Master only. Do not hardcode these raw values or restore a different client's changes. Follow [WHO safe listening guidance](https://www.who.int/news-room/questions-and-answers/item/deafness-and-hearing-loss-safe-listening/).

OutFX, Crystalizer, Dialog Plus, Smart Volume, X-Bass and EQ reported on. Surround reported off. The Flat preset only describes EQ. Start the comparison with OutFX disabled and verify the response. The [Linux headphone path](https://github.com/torvalds/linux/blob/v7.0/sound/hda/codecs/ca0132.c#L4811-L4858) still calls the DSP in that state. The driver's [routing notes](https://github.com/torvalds/linux/blob/v7.0/sound/hda/codecs/ca0132.c#L7620-L7640) describe a separate bypass that would lose DSP volume control. Reserve the name **Direct Mode** for a proven bypass with independently verified level control.

### 2. Match the headphones and the pads

The [original Beyerdynamic manual, pp. 7–8](https://api.beyerdynamic.de/amfile/file/download/file/986/#page=7) specifies 102 dB SPL at 1 mW and 500 Hz. At nominal impedance, that reference takes √(0.001 W × 250 Ω) = **0.50 V RMS**. This is a sensitivity reference, well above a sensible starting level. It cannot predict exposure from a mixer percentage. [Sensitivity and impedance together](https://benchmarkmedia.com/blogs/application_notes/14017381-headphone-impedance-and-sensitivity) determine voltage requirements.

[Creative's technical sheet](https://support.creative.com/kb/ShowArticle.aspx?c=&sid=200208) places 250 Ω in the High range. It lists 1.9 V RMS on the lowest setting and 3 V on Normal. Its High figure is 5.3 V, while the [product page](https://us.creative.com/p/sound-blaster/sound-blaster-ae-7) lists 5.6 V. Neither establishes the voltage at this module's socket with these headphones attached. Keep the lowest gain that gives clean peaks and useful knob travel. Consider higher gain only after checking attenuation, level and distortion under load, with separate approval.

- Start with the owner's **Elite Velour** pads. Keep fit and pad condition fixed while changing the signal path. Treat any comparison using stock Analytical or Balanced pads as a separate trial. Do not transfer frequency response or EQ recommendations across pad types without measurements.
- [DIY-Audio-Heaven measurements](https://diyaudioheaven.wordpress.com/measurements/brands-a-i/dt-1990-pro/) and a [Headphones.com review](https://headphones.com/blogs/reviews/beyerdynamic-dt-1990-pro-review) identify a treble emphasis around 8–8.5 kHz on the original model. If vocals or cymbals sound sharp, compare a small cut with flat playback at matched loudness. Avoid adding Crystalizer or extra bass to the baseline.
- Measure each of the ten Linux EQ bands individually to learn its center frequency, width, gain and overlap. A band index alone cannot identify an 8 kHz filter. Compare preset changes separately because the [preset setter](https://github.com/torvalds/linux/blob/v7.0/sound/hda/codecs/ca0132.c#L6152-L6183) writes DSP parameters. Verify restored response as well as mixer values.

### 3. Establish what reaches the card

The installed codec's `CA0132 Analog` playback node `0x02` advertised 16- and 24-bit PCM at 16, 44.1, 48, 88.2 and 96 kHz. Linux assigns [the analog stream](https://github.com/torvalds/linux/blob/v7.0/sound/hda/codecs/ca0132.c#L7240-L7256) to [the first DAC node](https://github.com/torvalds/linux/blob/v7.0/sound/hda/codecs/ca0132.c#L9621-L9638). Other nodes advertise higher rates. Their capabilities cannot be assigned to this path.

The [existing probes](compatibility.md#live-configuration-results-on-2026-12-31) accepted S32_LE with 32 reported significant bits at 44.1, 48 and 96 kHz, rejected S24_LE at format selection and rejected 192 kHz with S16_LE and S32_LE. Linux HDA [can put 24 significant bits in S32_LE](https://github.com/torvalds/linux/blob/v7.0/sound/hda/core/device.c#L922-L950). The [PCM layer can default the reported count](https://github.com/torvalds/linux/blob/v7.0/sound/core/pcm_native.c#L478-L506) to sample width. The [controller](https://github.com/torvalds/linux/blob/v7.0/sound/hda/common/controller.c#L165-L180) also [caps hardware precision](https://github.com/torvalds/linux/blob/v7.0/sound/hda/core/device.c#L751-L775). The priority is a **24-bit source in a 32-bit container**, with alignment tested. End-to-end precision remains open.

[AE-7 setup](https://github.com/torvalds/linux/blob/v7.0/sound/hda/codecs/ca0132.c#L7999-L8018) and [DSP, DAC and rate-converter flags](https://github.com/torvalds/linux/blob/v7.0/sound/hda/codecs/ca0132.c#L8440-L8452) point to 96 kHz internal configuration. The exact clock and conversion chain remain unmeasured. Compare native-rate 44.1 and 48 kHz sources against controlled conversion to 96 kHz, holding source content and level constant. Also test 88.2 kHz independently. Prefer the simpler source-rate path if results tie. Keep Creative's [Windows Direct Mode specifications](https://support.creative.com/kb/ShowArticle.aspx?sid=200221) for 384 kHz and the [DSD64 target](https://support.creative.com/kb/ShowArticle.aspx?c=&sid=200208) as separate research items.

## Proposed listening comparisons

| Use | First comparison | Evidence to collect |
| --- | --- | --- |
| Music and everyday listening | Stereo with output effects disabled, then EQ alone with the same pads | Matched loudness, vocal sharpness, bass, center image and clipping margin |
| Positional gaming | Game binaural rendering with card surround off, then game virtualization off with a supported multichannel source and card surround alone | Repeatable front/back and elevation judgments, latency and dropouts. [Riot documents the double-processing risk](https://playvalorant.com/en-gb/news/game-updates/valorant-patch-notes-7-07/). |
| Films and voice | Compare neutral stereo against Dialog Plus alone. Test Smart Volume separately for quiet listening | Speech clarity, dynamics, background noise and sync |
| Recording and monitoring | 48 kHz duplex with voice and playback processing disabled, then one effect at a time | Known mic source, peak and noise levels, round-trip delay, channel isolation and sustained XRUN count |

For games and monitoring, test DSP settings before chasing smaller buffers. The [driver constants](https://github.com/torvalds/linux/blob/v7.0/sound/hda/codecs/ca0132.c#L170-L174) and [delay callback](https://github.com/torvalds/linux/blob/v7.0/sound/hda/codecs/ca0132.c#L3906-L3929) estimate 13 ms of playback delay with DSP loaded and add 30 ms with OutFX and either Dialog Plus or Surround. The observed switches meet that extra-delay condition. These are driver estimates. Measure latency independently.

## Implementation order and acceptance

1. **Read-only level and format diagnostics.** Use `status --levels` for raw mixer values, dB scales, unknown or missing metadata, route, gain and effect flags. A separately confirmed `pcm probe` reports format width, storage width, subformat and reported significant bits separately. Use public fixture tests for inconsistent metadata and repeat `make isolation` with zero writes, PCM opens or desktop connections during status.
2. **Native transfer and safety tests.** The transfers in `src/audio.blood` default to 48 kHz S16_LE. S32_LE, signed 24-in-32 conversion, clipping rejection in measurements, short transfers and rollback passed on fixtures. Preview the [headphone reference](testing.md#headphone-reference) before a separately approved trial. Check the entire proposed profile as one transaction. Require separate approval for live audio and level changes. Reject unsupported formats without silent fallback. A successful probe establishes configuration only.
3. **Compare the physical paths.** Use the card's headphone jack as the reference, then the SB1521 3.5 mm and 6.3 mm outputs one at a time. [Creative's FAQ](https://support.creative.com/kb/ShowArticle.aspx?c=&sid=200206) reports reduced level when both sockets are occupied. A published [AE-7 line loopback](https://www.hardwareasylum.com/reviews/sound/creative_blaster_ae-7/page5.aspx) did not measure these headphone paths. Use a suitable external analyzer and representative 250 Ω test load before listening. Match both channels at 1 kHz within a proposed 0.1 dB. Compare response, channel balance across knob positions, polarity, noise, distortion plus noise, clipping, crosstalk and delay. Report analyzer limits, bandwidth, repeatability and load. Internal monitor capture cannot measure the analog amp or knob.
4. **Choose profiles from evidence.** Use randomized, level-matched comparisons with a hidden reference, informed by [ITU-R BS.1116-3](https://www.itu.int/rec/R-REC-BS.1116-3-201502-I/en). Separate audibility, preference and measured performance. If no repeatable disadvantage appears, keep the module for convenient volume control. Store pad type and measured settings separately from the [existing EQ-only file](testing.md#eq-profiles). No automatic gain increase on profile load.
5. **Investigate the filter before relying on it.** The mixer reported Slow Roll Off. The [preset table](https://github.com/torvalds/linux/blob/v7.0/sound/hda/codecs/ca0132.c#L779-L789) maps Fast to `0x80`, the same value sent by [AE-7 initialization](https://github.com/torvalds/linux/blob/v7.0/sound/hda/codecs/ca0132.c#L8418-L8422). The [getter reads a cache](https://github.com/torvalds/linux/blob/v7.0/sound/hda/codecs/ca0132.c#L5872-L5901). This is a potential startup or resume mismatch. Check a clean boot before mixer restoration, impulse response and restoration across resume before proposing a kernel change. Keep the [two existing kernel candidates](kernel.md) separate.

## Evidence scope

Research and local read-only inspection on 2026-12-31 UTC. Creative and independent card evidence was retrieved between 21:57:38 and 21:59:00. Headphone, listening and safety references were checked between 21:58 and 22:02. Linux source line references were checked against the original v7.0 files at 22:00:14 and 22:01:18. Local dB conversion was queried at 22:00:57. The public `ae7 status` and the matching codec report under `/proc/asound/card*/codec#*` were the hardware sources. The listening pass and PCM probes predate this review. No new playback, capture, live mixer changes, installations or firmware changes were performed.
