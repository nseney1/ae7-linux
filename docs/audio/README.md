# Audio quality with ae7-linux

Start with the symptom. A routing error can sound like a missing channel. An overloaded stage can sound harsh even with the headphone knob turned down. Changing several controls at once makes either fault hard to isolate.

This guide covers the Creative AE-7 and SB1521 and the audio principles behind the tests. The command examples use the current CLI. Research on codecs, software equalizers, loudness meters, limiters and restoration informs possible future work. Reading about an algorithm says nothing about its presence in card firmware.

## First checks

With an installed CLI, run these as your ordinary user from any directory. In a development checkout, build first and substitute `./build/ae7` for `ae7` from the repository root.

**Check the file first.** If `example.raw` holds two stereo frames of [16-bit raw PCM](signal.md#formats) at 48 kHz, run `ae7 analyze pcm example.raw 48000 S16_LE 2`. Compare the [sample peak and RMS](dynamics.md#levels) for left and right. A silent right channel here means every right sample in the file was zero. The check needs no sound device. Keep the [summary](../commands.md#offline-analysis) private.

**Check the card separately.** With sound device access, run

```sh
ae7 --version
ae7 status --levels
ae7 pcm reference sb1521-3.5 manual
```

The first command shows the build. The second reads the driver. The last previews the reference path without opening a stream. If the card is missing, ambiguous, inaccessible or the preview is blocked, keep that result. Do not change device permissions, raise gain or stop an audio service to force a test.

For the SB1521, use the inner 3.5 mm **headphone** socket, marked 6 in [Creative’s connection guide](https://files.creative.com/manualdn/Manuals/TSD/14188/7g41NgsIQX/SB%20AE-7%20-%20Quick%20Start%20Guide.pdf). The outer 3.5 mm socket is for a microphone. Check the module lead at the dedicated headphone output on the card. Software cannot sense the knob setting or establish that the module is attached.

A listener heard left then right through this socket on one Mint system. The recorded setup uses the original DT 1990 PRO 250 Ω with Dekoni Audio Elite Velour pads. No acoustic calibration or recommended EQ follows from that channel check. Consult the project compatibility matrix for the exact build and limits of each result.

## Choose a question

| Question | Read first | What to keep fixed |
| --- | --- | --- |
| Will a higher sample rate or more bits help? | [Samples and filters](signal.md) | Mastering, level, converter path |
| Is the file losing detail? | [Lossless and perceptual codecs](codecs.md) | Same original and decoder settings |
| Can I make dialogue clearer or peaks quieter? | [Levels, loudness and dynamics](dynamics.md) | Peak margin, listening level, excerpt |
| Should I change pads, EQ, surround or bass? | [Headphones, rooms and comparisons](listening.md) | Fit, renderer, placement, test position |
| Why does my mic sound muffled or echo? | [Capture and repair](restoration.md) | Source, gain, room, playback reference |
| Would smaller buffers or more threads help? | [Processing and latency](engineering.md) | Workload, duration, output and error behavior |
| How do I evaluate a claim or file a useful report? | [Evidence and review checks](evidence.md) | Device, build, route and test method |

## Before a live test

All stream examples here stop at preview. Opening a PCM device, writing controls, playing sound, recording or raising gain requires fresh, specific permission. Check the preview again just before the operation, including its return path. Allow for an unexpected switch to speakers. Start attenuated, with the knob low, headphones off your ears and other playback stopped. Stop on unexpected noise, routing or level changes. Check the current status again after any interruption.

Sound exposure depends on level and duration. Absolute sound pressure at your ears requires a calibrated measurement. A mixer value, digital peak or codec bitrate cannot establish it. See [WHO safe listening guidance](https://www.who.int/news-room/questions-and-answers/item/deafness-and-hearing-loss-safe-listening/) and the [NIOSH discussion of exposure duration](https://www.cdc.gov/niosh/noise/about/noise.html).

Keep local recordings, application names, device identifiers that identify an individual and personal file paths out of shared reports. The [report checklist](evidence.md#reporting) gives an example with synthetic data.
