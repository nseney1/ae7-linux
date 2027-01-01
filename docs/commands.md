# ae7 command reference

Run `ae7 --help` for the installed syntax. In a checkout, build with `make` and substitute `./build/ae7`. Uppercase words stand for values. Brackets mark optional arguments and a vertical bar separates choices. Quote labels containing spaces. Hardware requests identify the AE-7 each time.

## Start here

```sh
ae7 --version
ae7 status --levels
ae7 pcm probe stereo 48000 S16_LE
```

These commands identify the build, read controls and preview a configuration. A preview may explain why a request would be blocked. Check the output before taking further action. A successful preview establishes neither a usable stream nor an audible route.

- `ae7 --version` prints the package version without accessing audio.
- `ae7 status [--levels] [--watch MS]` reads the hardware once. Add driver dB scales or wait 1 to 60000 ms for at most one event. Run again to refresh. Driver dB values cannot tell you the sound pressure at your ears.

## Offline analysis

- `ae7 analyze pcm FILE RATE FORMAT FRAMES` reads one local stereo file and reports digital levels. It accepts no options, prompts for nothing and creates no file. It never queries the card, contacts a sound service, plays samples or changes gain.

Use a regular file on a trusted local filesystem. Supply headerless signed little-endian samples in left, right order. The path must be valid UTF-8. Use `./-file` for a name starting with a dash. Supply decimal numbers without signs or leading zeros.

| Argument | Accepted values |
| --- | --- |
| RATE | 44100, 48000, 88200 or 96000 Hz |
| FORMAT | `S16_LE` uses four bytes per frame. `S24_IN32_LE` and `S32_LE` use eight. Right-justify and sign-extend each 24-bit sample. |
| FRAMES | Exact number of stereo pairs, from 1 through 10 × RATE |

Success returns 0 and prints one UTF-8 JSON line of at most 4096 bytes including the newline. The object identifies its `schema` as `ae7.analysis.v1` and includes `rate_hz`, `format`, `frames` and a `channels` array.

| Field | Meaning |
| --- | --- |
| `slot` | `FL` first, then `FR` |
| `zeros`, `positive_full_scale`, `negative_full_scale` | Per-channel counts of zero and of the most positive and most negative values the source format can represent |
| `peak_abs` | Largest magnitude in original integer units, including for 24-bit input |
| `state` | `silence` if every sample is zero, otherwise `signal` |
| `peak_dbfs`, `rms_dbfs` | Sample peak and whole-channel RMS relative to [digital full scale](audio/dynamics.md#levels). Both are `null` for silence. |

Keep the summary private. Use it only after a successful exit and a complete line. Ordinary errors return 1 and print an `ae7:` diagnostic on stderr. Discard any output after an interruption or write failure. See the [worked example and input checks](testing.md#offline-analysis).

## Controls and profiles

- `ae7 route TARGET [VALUE] [--accept-levels] [--restore] [--apply]` selects a route, mute state, volume, source or amplifier setting.
- `ae7 route set CONTROL VALUE [--restore] [--apply]` addresses a supported control by its full name. Use the observed label or raw value.
- `ae7 route channel GROUP INDEX RAW|on|off [--and TARGET ...] [--restore] [--apply]` selects one zero-based channel of `master`, `front`, `surround`, `center`, `lfe` or `capture`.
- `ae7 profile save-eq NEW_FILE` saves ten raw EQ values in a new v1 file.
- `ae7 profile load-eq FILE [--restore] [--apply]` previews those ten values on this card.
- `ae7 profile save-listening PURPOSE NEW_FILE | migrate-eq FILE PURPOSE NEW_FILE` creates a v2 listening profile. Use `ae7 profile migrate-eq` for the second form. It combines the old bands with three current switches.
- `ae7 profile load-listening FILE [--renderer none|card|external] [--restore] [--apply] (music, gaming, film, monitoring)` previews a v2 profile. The words in parentheses list the purposes recorded in a profile. They are not extra arguments to load it.

Choose `speakers`, `headphones`, `5.1`, `auto`, `mic`, `line`, `mute`, `unmute`, `capture-mute` or `capture-unmute`. Supply a raw value for `volume` or `capture-volume` and the exact observed choice for `source`, `gain` or `boost`. Join up to 64 requests with `--and`. The card and module share one headphone path.

Profile saves and migration **create files immediately**. For listening comparisons, name one renderer and avoid applying two spatial effects. Read the [profile guide](testing.md#eq-profiles) before switching.

## Streams

- `ae7 pcm probe PATH RATE S16_LE|S24_LE|S32_LE [--period N --buffer N] [--apply]` asks for the exact PCM configuration. A confirmed probe opens and prepares the device without sending or collecting samples.
- `ae7 pcm test PATH [--rate RATE --format S16_LE|S32_LE] [--period N --buffer N] [--apply]` plays channel markers, meters input, or does both for duplex.
- `ae7 pcm test headphones [--peak 32|256|512] [--apply]` temporarily selects the headphone route. The default digital peak is 32 out of 32768.
- `ae7 pcm play FILE RATE S16_LE|S24_IN32_LE|S32_LE FRAMES [--period N --buffer N] [--apply]` uses exact headerless stereo samples. Supply the frame count and original format. No sample rate conversion or automatic attenuation occurs.
- `ae7 pcm meter SOURCE RATE S16_LE|S32_LE FRAMES [--period N --buffer N] [--apply]` reports capture statistics without saving audio.
- `ae7 pcm record SOURCE NEW_FILE RATE S16_LE|S32_LE FRAMES [--period N --buffer N] [--apply]` captures at most ten seconds to a new private stereo file.
- `ae7 pcm measure line left|right CALIBRATION_FRAMES|uncalibrated idle|loaded [--period N --buffer N] [--apply]` measures simultaneous playback and capture. It requires an independently verified, attenuated analog loopback.
- `ae7 pcm optical ac3 stereo|5.1 FILE` checks continuous 48 kHz IEC 61937 bursts. Encoded transmission is disabled.

Paths are `stereo`, `5.1`, `digital`, `input`, `monitor` and `duplex`. Periods span 32 to 1024 frames. Buffers hold two to eight whole periods. Defaults are 128 and 512 frames. A [digital playback test](testing.md#optical-output) requires a verified PCM receiver and `--receiver pcm` before any size arguments.

Sources are `mic`, `line`, `sb1521-built-in`, `sb1521-3.5`, `sb1521-6.3`, `headset` and `monitor`. Confirm the [physical input](testing.md#named-inputs-and-recordings) separately. For playback, `S24_IN32_LE` means signed 24-bit values right-justified and sign-extended to four bytes. Check the [file layout and peak](testing.md#program-material) first.

## Listening and speakers

- `ae7 pcm reference direct|sb1521-3.5|sb1521-6.3 manual|auto [--rate RATE --format FORMAT | --material FILE RATE FORMAT FRAMES] [--apply]` previews a headphone reference using a marker or specified material.
- `ae7 pcm compare OUTLET PURPOSE none|card|external TRIAL [same source options as reference] [--apply]` previews one processing comparison. Use the outlet choices above and the same purpose names as the listening profile.
- `ae7 pcm speaker stereo|5.1 FL|FR|RL|RR|FC|LFE [--bass front|rear|both RAW] [--hz HZ] [--rate RATE --format FORMAT] [--apply]` previews one isolated channel. Verify the wiring, speaker range and crossover before testing.

For a [processing comparison](testing.md#processing-comparisons), choose `dry`, `flat`, `band INDEX RAW`, `preset LABEL`, `filter OBSERVED TARGET`, `profile FILE`, `surround RAW`, `crystalizer RAW`, `dialog RAW`, `smart RAW SETTING` or `bass RAW CROSSOVER`. Verify the connection by hand. The SB1521 inner 3.5 mm socket is for headphones, the outer one for a microphone.

## Consent and recovery

**Routing, loading and stream commands preview by default.** Obtain permission before each live operation. Stop other playback, lower levels and keep headphones off your ears. Put `--apply` last. Read the entire review before entering its exact response. EOF or a mismatch cancels the request. A change to gain or boost also needs `--accept-levels` and separate confirmation.

For eligible previews, `--save-review NEW_FILE` writes a private record. Use `--expect FILE` on the same request before `--apply` to require a matching state and fresh challenge. Only that mode accepts piped confirmation. File playback, recording and digital playback tests require a terminal. See the [review procedure](testing.md#constrained-review).

Use `--restore` for a temporary route or profile change. Restoration is conditional. An error, competing change or unplug can leave a different state. Allow cleanup to finish, read status again and inspect any partial file. A watch timeout succeeds. Failed or cancelled operations return a nonzero status. See [troubleshooting](testing.md#troubleshooting) and the [compatibility matrix](compatibility.md).
