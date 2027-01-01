# Speech, echo and restoration

[Audio guide](README.md) · [Levels](dynamics.md) · [Privacy](engineering.md#privacy)

## Speech

Start with source identity. A driver selecting Microphone and a desktop displaying Line In can coexist. Neither identifies the source reaching a recording. The module’s 3.5 mm **mic** jack is the outer one. [Creative’s guide](https://files.creative.com/manualdn/Manuals/TSD/14188/7g41NgsIQX/SB%20AE-7%20-%20Quick%20Start%20Guide.pdf) gives the 6.3 mm microphone input priority when both external microphone sockets are occupied. Verify the physical source and any built-in microphone separately.

These commands inspect the current controls and preview a one-second meter. They leave the input selection alone and capture no sound.

```sh
ae7 status --levels
ae7 pcm meter sb1521-built-in 48000 S16_LE 48000
```

Check mute, boost, gain, processing switches and source. A stock Wedge Angle value of 10 against an advertised 20–180 range is a driver readback defect. Preserve the raw result. Do not write a plausible number over it. An active Voice Focus configuration with invalid angle metadata blocks the test. The actual microphone response remains unmeasured.

For a separately approved physical test, distinguish silence, known stimulus and source exclusion. Keep other inputs quiet and check that removing the intended stimulus changes the result. Check leakage and source priority separately. A meter can show activity without identifying its origin. The What U Hear endpoint is a separate monitor path. It cannot measure the headphone amplifier or knob.

**Choosing an experiment**

| Problem | Candidate | What can go wrong |
| --- | --- | --- |
| Rumble | A restrained high-pass filter after identifying the source | Lost low voice energy or a changed tone |
| Steady narrow interference | A measured narrow cut | Ringing or an audible hole if the frequency moves |
| Varying background noise | Frequency-dependent suppression | Speech consonants lost, unnatural changing tones or pumping |
| Uneven level | A separately tested [compressor](dynamics.md#compression) | Raised noise, clipped transients or distracting gain motion |
| Playback leaking into a mic | A time-aligned echo reference | Missing near-end speech during overlap |

These are possible experiments. The card’s VoiceFX, Voice Focus, mic leveling and Noise Reduction controls do not disclose their algorithms. A [2026 time-varying biquad study](https://arxiv.org/abs/2603.02794) uses a small learned controller to update filter coefficients. An independent implementation would need stability, coefficient-transition, latency and worst-case level checks. Compare speech preservation, background quality and overall quality independently, following the dimensions of [ITU-T P.835, July 2026](https://www.itu.int/ITU-T/recommendations/rec.aspx?rec=p.835). Also check intelligibility and delay. A single overall score can hide a lost consonant.

## Echo

Acoustic echo cancellation estimates the return of loudspeaker content at the microphone. It needs the playback reference reaching the speaker path and a time relationship to the microphone stream. [The Speex manual](https://www.speex.org/docs/manual/speex-manual/node7.html) explains why late or misaligned references impair cancellation. A nominally identical sample rate does not establish clock agreement.

Test near-end speech alone, far-end playback alone and both at once. The last case is called double-talk. Add a delay step, a drifting clock and a changed acoustic path. Check echo reduction in far-end-only intervals and near-end preservation during overlap. A [November 2026 delay-estimation preprint](https://arxiv.org/abs/2611.33689) examines stabilization under double-talk. Treat it as a research candidate. Establish a conventional delay estimator and bounded adaptive baseline first.

In the generated comparison the strongest return moved from three to five frames. A frozen estimate from the old path made the residual worse than leaving the input alone. Retraining on a separate far-only interval removed this particular echo. Updating through overlap removed wanted content, and a clipped input could get worse even with the correct path. The [process costs](../performance.md#generated-echo-comparison) cover synthetic signals with exact timing and known overlap labels. No speech, live source or real echo was measured.

A second [generated test](../performance.md#blind-echo-decisions) hid the labels during adaptation. It used exactly the same reference and microphone values for two different situations. In one, the echo grew louder. In the other, the desired nearby signal followed the playback. The detector made the same update in both, removing much of the desired signal in the second. A quieter result can hide lost content.

The current CLI does not set up an echo canceller or automatically monitor the microphone. Keep playback and capture permissions separate. Avoid a feedback path through nearby speakers. Stop on a wrong source, discontinuity, clock loss or an unexpected output.

## Repair

Preserve the original. Any repair creates a new, explicitly identified derivative. The current CLI provides diagnostic counts and a separately authorized bounded recording. It implements no repair algorithm.

| Input problem | What can be inferred | Evaluation |
| --- | --- | --- |
| Hard clipping | [Declipping](https://arxiv.org/abs/2007.07663) estimates values consistent with saturation and assumptions about the source | Preserve trusted samples, check new peaks and compare with a known original clipped for the test |
| A missing span | [Inpainting](https://arxiv.org/abs/2001.02480) estimates content inside a gap | Check continuity, rhythm, tone and amplitude at both boundaries against a known reference |
| Missing high frequencies | [Bandwidth extension](https://arxiv.org/abs/2609.38502) predicts spectral content | Examine added tones, transient changes, image stability and behavior on silence |

Use synthetic fixtures or consented local material with known ground truth. Keep private voice data and device recordings out of published benchmarks. Report error on the affected interval separately from error on trusted samples. Include both objective comparisons and blinded listening. A plausible reconstruction cannot establish the discarded waveform. Never use repair to hide a transfer fault, a clipped qualification trial or an XRUN.
