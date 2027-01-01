# What compression changes

[Audio guide](README.md) · [Samples](signal.md) · [Dynamics](dynamics.md)

**Data compression** reduces storage or transmission rate. **Dynamic range compression** changes how loud and quiet passages relate. A lossless file can faithfully contain a heavily compressed mix. Converting that file cannot undo a producer’s choices.

| Goal | Approach | How to check |
| --- | --- | --- |
| Keep an original for future work | Retain the original and a verified lossless copy | Compare the decoded PCM, format, channels and metadata separately |
| Reduce network or storage cost | Choose a perceptual codec for the actual content and player | Compare controlled decodes at matched levels |
| Make dialogue easier to follow | Evaluate dialogue processing and [dynamics](dynamics.md) separately | Compare intelligibility, artifacts and peak level |
| Preserve a pre-encoded receiver stream | Use a dedicated validated transport with a compatible decoder | Check complete bursts and receiver mode |

The current CLI reads identified raw stereo PCM for [offline analysis](../commands.md#offline-analysis) and separately reviewed file playback. It provides no FLAC, MP3, AAC or Opus decoder. Keep media decoding separate. Never pass a container, packet or digital carrier to a raw PCM command.

## Lossless

[FLAC, RFC 9639](https://www.rfc-editor.org/rfc/rfc9639.html) can exploit channel correlation and predict samples from earlier ones. The decoder reconstructs the exact integers by including the encoded prediction errors. A verbatim block is available when a predictor offers little benefit. The choice of compression effort affects work and file size. Correct lossless decodes retain the same samples.

To check preservation, compare frame count, rate, valid bits, channel map and decoded integer values with the original. Use the same alignment at both ends. Compare tags and artwork separately. A different container can have different bytes around identical audio. Keep original material private and retain a copy before any conversion.

A 2026 [Interspeech benchmark](https://www.isca-archive.org/interspeech_2026/long26_interspeech.pdf) explored byte-level language modeling for lossless coding through 24-bit audio. The authors reported diminishing compression improvements as bit depth increased beyond 8 bits. An implementation decision would also need memory, CPU, random access, deterministic decoding and long-term interoperability evidence. Ratio alone cannot improve reconstructed sound.

## Lossy

[MPEG-1 Layer III](https://mpeg.chiariglione.org/standards/mpeg-1/audio.html) and [AAC](https://mpeg.chiariglione.org/standards/mpeg-2/advanced-audio-coding.html) are perceptual codecs. An encoder can spend fewer bits in regions where nearby sounds mask quantization error. A real listener can still hear an artifact. [Herre and colleagues’ 2026 AES review](https://aes.org/publications/elibrary-page/23437.pdf) documents time, frequency and spatial effects. Useful comparisons include a transient preceded by quiet, sustained tones, dense high-frequency content and a stable stereo image. Listen for a smear before the transient, unstable tones, changed bandwidth or an image that wanders.

[Opus](https://www.rfc-editor.org/rfc/rfc6716.html) combines linear prediction and transform coding. Frame duration, audio bandwidth, bitrate, channel coupling and complexity all matter. Include the [decoder specification updates](https://www.rfc-editor.org/rfc/rfc8251.html) when evaluating an implementation. A printed sample rate and bitrate alone cannot establish perceptual transparency.

A 2026 [preprint by Martin and Hennequin](https://arxiv.org/abs/2610.20246) illustrates why sample selection matters. Their first 128 kbit/s comparison did not detect a significant difference and also missed the stated equivalence criterion. For a second test, they selected 10 of the 21 listeners who were most sensitive to differences and 8 of the 23 excerpts that were hardest to encode transparently. The authors detected degradation at 128 kbit/s and reported equivalence at 160 kbit/s under those conditions. These results cannot set a universal threshold for another encoder, signal or listener.

**Compare the same source.** Encode each candidate directly from the same lossless master. Preserve the original rate and channel layout where possible and document any conversion. Account for encoder delay, trim, channel mapping and level metadata. [Ogg Opus, RFC 7845 §5](https://www.rfc-editor.org/rfc/rfc7845.html) recommends applying header Output Gain by default. A normalization adjustment must combine with that gain. Check actual decoded peaks before comparing. Re-encoding a lossy file into a lossless one preserves the available decode and its existing errors.

## Local comparison

In a separate test on 2027-01-01 UTC, the installed [FFmpeg codecs](https://ffmpeg.org/ffmpeg-codecs.html) were given generated stereo sweeps, each one second and one frame long. At 44100, 48000, 88200 and 96000 Hz the FLAC round trip matched every 16-bit and packed 24-bit sample. The same encoder wrote 24 valid bits for 32-bit input. The decoded files were the expected length, but their samples differed. Check the declared precision as well as the final bytes. Packed 24-bit files use three bytes per sample. The [AE7 analyzer](../commands.md#offline-analysis) instead requires four sign-extended bytes for that precision.

A separate 48000 Hz Opus comparison used 20 ms packets at four target bitrates. Removing one complete [Ogg page](https://www.rfc-editor.org/rfc/rfc3533.html) shortened each decode by 960 frames. A second lossy encode increased squared error on both channels. These observations apply to the selected tools and generated files. They cannot rank listener preferences or determine a transparent bitrate. No general codec is included in AE7.

A [stored-file comparison](../performance.md#stored-file-seeks) then asked for the same excerpt by seeking and by decoding from the beginning. All 60 FLAC seeks matched their own full decodes. None of the 40 direct Opus seeks did, even though the lengths matched. Explicit requests to fill missing packets preserved duration in both tested decoders. They changed samples outside the gaps too. Keep the original for comparison. These specific results cannot establish a general property of either format.

## Neural

Some neural codecs replace or augment traditional coding stages with learned representations. [BSCodec at EACL 2026](https://aclanthology.org/2026.findings-eacl.245/) splits spectral regions and compresses them separately. [A 2026 token-completion preprint](https://arxiv.org/abs/2609.38502) predicts missing high-frequency content. [The optional Opus 1.6 speech bandwidth extension](https://opus-codec.org/demo/opus-1.6/) also generates high frequencies from a narrower input. A plausible estimate can sound preferable while differing from the original.

Keep learned enhancement opt-in and retain the unaltered decode. Evaluate speech, tonal music, transients, room ambience, unusual noises and silent intervals independently. Log model version, rate, memory, time to first output, packet loss behavior, licensing and repeatability. A convincing speech demo gives no evidence of stereo music performance.

## Transport

Optical stereo PCM, encoded passthrough, live encoding and mirroring have distinct device and receiver requirements. [IEC 61937-3](https://webstore.iec.ch/en/publication/67665) covers AC-3 and enhanced AC-3 bitstream transport. The public scope statement does not establish conformance of any implementation.

`ae7 pcm test digital` previews the stereo plan. `ae7 pcm optical ac3 stereo FILE` inspects an existing file in a restricted preframed AC-3 subset. Neither preview sends audio. **The normal build refuses encoded transmission.** Only an isolated test binary includes simulated positive decoder feedback.

Keep all carrier bytes outside ordinary sample gain, resampling, dithering, EQ, mixing, loudness metering and channel rearrangement. An active mirror can add an unintended destination. A future real test needs separately approved equipment, verified mode and lock, matching status, known content, independent channel confirmation and restoration checks. Never use an unknown receiver or fall back to analog output.
