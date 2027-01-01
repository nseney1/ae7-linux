# Checking an AE-7 on Linux

Use [offline analysis](#offline-analysis) to inspect a file without sound hardware. For a hardware check start with the card and the ALSA mixer. The first two read-only steps work without a desktop sound server. Use a terminal with normal access to the sound device. The inspection commands below never start audio playback or capture. No checkout is needed. Review results locally because listings can include unrelated devices and application names.

## Offline analysis

For a local `example.raw` containing exactly eight zero bytes, run

```sh
ae7 analyze pcm example.raw 48000 S16_LE 2
```

Expect one `ae7.analysis.v1` JSON line with two frames. Both `FL` and `FR` should show `zeros` of 2, zero endpoint counts, `peak_abs` of 0, `state` of `silence` and `null` for both dB fields. Use the [command reference](commands.md#offline-analysis) to interpret other results. Analysis has no playback, gain, review or file output mode. It requires no device permissions or desktop session.

* Use a stable regular file on a trusted local filesystem. The CLI rejects a final symlink. A regular file can still reside on a network mount, where reads may stall. Keep remote and untrusted storage out of this check.
* Confirm the [layout](audio/signal.md#formats) independently. Size must match the declaration exactly. Check the sign extension of every 24-bit word. A pattern matching an aligned IEC 61937 preamble causes refusal even if those bytes occurred by chance in PCM. A successful read cannot identify a mislabeled source.
* The result covers the bytes read into memory. The reader checks for changes during input, but matching metadata cannot prove content equality. A later playback request needs its own fresh review and permission.
* The CLI omits the path and samples from its reports. Command history and process listings can still contain the path. Keep both the invocation and summary private. After cancellation, a broken pipe or `ae7: output failed`, discard stdout even if it looks complete.

## Native CLI

Build with `make` from the checkout root. These commands make no mixer changes and open no PCM stream.

```sh
./build/ae7 status
./build/ae7 status --levels
./build/ae7 status --levels --watch 100
./build/ae7 status --watch 2000
./build/ae7 route headphones
./build/ae7 route headphones --and set 'EQ Band0 Playback Volume' 22 --and channel front 1 31
./build/ae7 route mute --restore
./build/ae7 route set 'FX: Equalizer Preset Switch' 'Jazz'
./build/ae7 pcm probe stereo 48000 S16_LE
./build/ae7 pcm probe duplex 48000 S16_LE --period 64 --buffer 256
./build/ae7 pcm test headphones
./build/ae7 pcm reference sb1521-3.5 manual
./build/ae7 pcm test monitor
```

Status prints one line per control. The bracketed numbers are index, device and subdevice in that order. A value like `available=0/1` means the driver reported no free subdevice at that instant. The DSP boot message is an independent check. Status can report firmware presence on disk, but cannot infer the current DSP state from it. The watch accepts 1 through 60000 ms and exits after the first event or timeout. Disconnection and other errors exit nonzero.

Use `--levels` for separate `LEVEL` rows after the original mixer inventory. Each includes the full key, channel and raw value when available. Signed hundredths of a dB and the scale range come from libasound. A mute sentinel prints as `mute`. Unsupported scales, unreadable controls and outliers are marked unknown. A device error or a competing change during conversion invalidates the report. Never add Master and Front readings to estimate acoustic level. A watch reports the initial snapshot. Run status again after a change.

Join up to 64 route requests with `--and`. Use `channel GROUP INDEX VALUE` for one raw volume or switch. Groups are `master`, `front`, `surround`, `center`, `lfe` and `capture`. Indices start at zero. Use an integer for volume and `on` or `off` for a switch. Other channels retain their observed values. Conflicting edits, unsupported keys or incompatible metadata reject the whole request. Confirm channel placement independently.

### Live operations

**Get explicit operator approval before any live write, gain increase, stream open, playback or capture.** No example above uses `--apply`. Append it last to see a fresh terminal review. Check the hardware identity, current values, proposed settings, stream parameters and restoration scope before typing `APPLY` exactly. Gain or boost changes and potential activation of cached higher settings require `--accept-levels` and the distinct answer `APPLY LEVELS`. A file or an earlier preview grants no permission. EOF, any other answer or a stale review cancels. Unconstrained requests refuse piped confirmation. An unchanged mixer plan has no live step.

| Operation | Effect with `--apply` |
| --- | --- |
| `route speakers`, `route 5.1`, `route headphones` | Select a manual output and disable automatic switching. Speaker targets also set the layout. |
| `route auto` | Enable automatic selection. A cached manual choice can differ from the active jack. |
| `route mic`, `route line`, `route source 'Line In'` | Select the shared input. A spurious Front Microphone choice on stock AE-7 kernels is rejected. |
| `route mute`, `route unmute`, `route capture-mute`, `route capture-unmute` | Set the master or capture switch across its channels. |
| `route volume N`, `route capture-volume N` | Set all channels to a raw driver value. Check the range in status. This is not a percentage. |
| `route gain LABEL`, `route boost LABEL` | Use an exact quoted enum label from status, including spaces. Never raise either during an unrelated test. |
| `route set CONTROL VALUE` | Change a supported processing switch, EQ band, filter, preset or crossover. Use exact names and labels, `on` or `off` for switches, and raw integer steps. A generic IEC958 request can turn output off. Only the optical plan can enable it. |
| `pcm probe PATH RATE FORMAT` | Configure, read back and close. No audio transfer. Formats are `S16_LE`, `S24_LE`, `S32_LE`. |
| `pcm test PATH` | Send identification tones or measure capture peaks. Defaults to 48 kHz S16_LE. No recording is saved. |
| `pcm play FILE RATE FORMAT FRAMES` | Play the exact reviewed stereo PCM file through the analog endpoint on the current route. |
| `pcm test headphones` | Temporarily select Headphone, hold locks through stereo playback and restore the route. Requires the known Low gain label, known output scales and no reviewed playback control above 0 dB. |

For a temporary mixer check use `--restore` before `--apply`. Ordinary route changes persist until another client, the user or the driver changes them. A switch that could activate stored higher headphone gain or mic boost, including during rollback, requires `--accept-levels` before `--restore` or `--apply`. Check the preview first. The tool never turns those levels up automatically. When a transition needs both channels muted during preparation it remembers the exact switch state of each channel, including a previously muted channel. Manual output changes check Master, Front and any additional channels needed for the current or requested layout. If a guarded level changes, restoration can stop to avoid reactivating an output at an unexpected level. Read status and resolve conflicts before making another change.

During a transfer the CLI locks the reviewed controls, including when no mixer write is requested. A new control event invalidates the transfer. Playback, capture and nonblocking drain each have a 250 ms inactivity deadline. The total limit is planned duration plus one second. A direction making progress cannot extend the other direction's deadline. A false wake allows one immediate retry. Further false wakes delay that direction, initially by at most half a period or 1 ms, whichever is shorter. During the first buffer after progress the pause is capped at a period, then at 8 ms. Cancellation, errors and the peer remain monitored. The CLI stops on XRUN or suspend and never replays data. Ctrl+C requests cancellation and conditional cleanup. On a partial restoration, read status before taking further action. A disconnected device or forced process exit can prevent recovery. Probes and status never lock controls.

The inventory checks the returned card, device, subdevice and direction. A PCM request currently needs exactly one subdevice on each selected direction. Status keeps reporting unexpected counts for diagnosis. The configured stream must still identify the sole subdevice when the channel map is checked. A transfer rechecks both the map and the stream identity after event subscription. Any playback probe or transfer stops if the analog-to-optical mirror is on or changes before opening. Check the actual optical path separately.

A probe preview shows only the requested configuration. A confirmed probe reads back interleaved access, channels, rate, period, buffer and format. It also reports format width, physical storage width, subformat, reported significant bits and the channel map where available. A six-channel control can have an unused zero tail for stereo. Unknown positions do not establish physical jack order. Conflicting precision metadata stays visible. No field establishes converter precision. During a live probe libasound may open a separate writable control descriptor for PCM subdevice selection. Inspect its actual ioctls. No mixer lock or write, other device, audio start, sample transfer or socket is allowed. A status or preview trace must have only read-only control access.

The PCM paths are `stereo` and `5.1` for analog playback, `digital` for optical PCM, `input` for analog capture, `monitor` for What U Hear and `duplex` for simultaneous analog stereo I/O. A PCM test uses the current mixer route unless the dedicated `headphones` target is selected. Set the correct speaker layout and verify the receiver before output tests.

To choose a signal rate and width, append `--rate RATE --format FORMAT` to `pcm test PATH` before any buffer options. Choose 44100, 48000, 88200 or 96000 Hz and S16_LE or S32_LE. A successful preview does not guarantee negotiation. No format conversion or resampling occurs on negotiation failure.

For these six paths, use `--period N --buffer N` in that order before `--apply` on a probe or a test. Both sizes are frames. The CLI accepts periods of 32 to 1024 frames and buffers of two to eight whole periods. The defaults are 128 and 512 frames. Both directions of a duplex operation must accept the exact sizes. Small buffers can overrun or underrun during transfers even after configuration succeeds. Measure latency with a physical loopback. The separate headphone test always uses the defaults.

The `signal buffer bytes` figure covers the stored tone samples and interleaving block only. The test uses a half-second slot per channel with silence and fades. The first five slots use 500 Hz and the sixth uses 80 Hz. Peak 32/32768 (−60.2 dBFS) can be inaudible. The headphone test also accepts `--peak 256` or `--peak 512` (−42.1 or −36.1 dBFS). These are digital amplitudes. Sound pressure depends on equipment and settings. Start with the knob low, headphones off your ears and no unrelated playback. Never increase the level to compensate for an unchecked connection. For the [observed result](compatibility.md#operator-result), the stereo order was left then right.

### Headphone reference

`ae7 pcm reference sb1521-3.5 manual` previews the inner 3.5 mm socket. Use `direct` for the card's headphone jack or `sb1521-6.3` for the larger module socket. Select one connector at a time. All three share the same driver route. The selection records the intended physical path, which software cannot verify. With `auto` in place of `manual`, jack policy may select speakers. Monitor the inactive path too.

Use an attenuated Master, known Low gain and a Front level at or below its runtime unity point. Never infer acoustic output from these settings. A preexisting mute, unknown scale, positive playback level on either path or changed observation blocks the reference. Review the processing and EQ settings. The reference temporarily disables OutFX. It does not establish Direct Mode. When switching is needed the CLI first mutes Master, changes the processing and route under lock, verifies dependencies and restores the exact reviewed Master channels. After playback it closes the stream, reverses the sequence and verifies the result. A failed prerequisite can keep the path muted. Inspect status before deciding what to do next.

The reference defaults to one second at 48 kHz S16_LE, left then right at 32/32768 peak. Append `--rate RATE --format FORMAT` for a supported test format or `--material FILE RATE FORMAT FRAMES` for an exact [stereo file](#program-material). The file may reach full scale. Review that peak separately. Constrained saved reviews work for tones only. Use an analyzer and an appropriate load before listening. Follow the [headphone protocol](headphone-quality.md) for pad condition, matching, bandwidth, noise, distortion, isolation and restoration. The compatibility command `pcm test headphones` remains a route and channel identification test with the current processing settings.

### Processing comparisons

Start with `ae7 pcm compare sb1521-3.5 music none dry`. Use the same three outlet names and optional source arguments as the headphone reference. Comparisons use manual headphones. Declare a purpose (`music`, `gaming`, `film` or `monitoring`) and a spatial renderer. Choose `external` for content with existing spatial processing, `card` for the card's Surround stage alone, or `none`. This declaration cannot inspect the mix. The CLI rejects contradictory requests. Every command previews first.

| Trial | Intended difference from the reference |
| --- | --- |
| `dry` | OutFX off. Establish a control run and repeat after each comparison. |
| `flat`, `band 4 22`, `preset Jazz` | EQ only. Start with cached Flat and all ten values at 24. Change one band from 0 through 9, or one exact preset label. |
| `crystalizer 32`, `dialog 32`, `surround 32` | Enable just the named stage at the supplied raw amount. Only Surround requires the card renderer. |
| `smart 32 Night`, `bass 32 8` | Smart Volume with a setting, or X-Bass with its own crossover. Use the observed ranges and enum labels. |
| `filter OBSERVED TARGET` | OutFX off. Use exact quoted filter labels. An independently established starting filter must agree with the cache. A mismatch blocks the operation. |
| `profile FILE` | Read a matching v2 purpose, enable only its requested EQ, Surround and OutFX switches and turn the remaining output effects off temporarily. This is a multi-setting comparison. |

The values illustrate command syntax. They are not recommended settings. Use the same source and compare at matched output levels with the [headphone protocol](headphone-quality.md). The driver can return [stale band, preset or filter values](kernel.md#filter-and-eq-follow-up). Verify the physical baseline, change and recovery independently. A failed restoration may leave Master muted. Never use a cached filter label as its own independent observation.

### Program material

`ae7 pcm play FILE RATE FORMAT FRAMES` requires a regular, headerless, interleaved two-channel file in left then right order. Specify the exact number of stereo frames and a test rate above. The maximum is ten seconds. Extra bytes and incomplete frames fail. S16_LE uses two signed little-endian bytes per sample. S32_LE uses four. S24_IN32_LE is a sign-extended, right-justified signed 24-bit value stored in four bytes. The CLI range-checks it and multiplies by 256 for S32_LE output. Packed three-byte samples, container headers, compressed streams and native S24_LE playback are unsupported. Only use a source whose format you have independently confirmed.

Review the displayed output peak relative to full scale. There is no normalization, attenuation or conversion to a different rate. Extreme vectors belong only in isolated tests. Use the terminal for this command. It refuses saved reviews and rechecks the complete private in-memory snapshot, file identity and timestamps after confirmation. The second read compares up to 4096 frames at a time with the first snapshot. No input file access occurs during sample transfer.

### Analog speakers

`ae7 pcm test 5.1` now requires a manual Speakers route with the 5.1 layout already selected. It reviews the complete level, mute and bass configuration. For one isolated slot, `ae7 pcm speaker 5.1 RL` previews a temporary switch under Master mute with OutFX and redirection off. Select `FL`, `FR`, `RL`, `RR`, `FC` or `LFE`. For `stereo`, only FL and FR are valid. Require an exact reported map for both the six-channel test and isolated trials. Reported slots cannot establish cable placement.

Each trial sends a single half-second slot at peak 32/32768. The identification tone defaults to 500 Hz, or 80 Hz for LFE. All other digital slots are zero. Use `--hz HZ` for an integer test frequency from 20 to 1000 within the connected equipment's verified bandwidth. Optional `--rate RATE --format FORMAT` follows. Lower all outputs, disconnect headphones and verify cabling and speaker suitability before any authorized playback.

For a bass comparison preview, use `ae7 pcm speaker 5.1 RL --bass rear 10 --hz 40`. The group (`front`, `rear`, `both`) selects which full-range flags to turn off. The rear group also programs center/LFE. The raw speaker crossover follows group selection and enabling redirection. The test does not change the X-Bass slider to force agreement. A [driver cache discrepancy](kernel.md#speaker-crossover-and-delay) can block reconfiguration or restoration even when slider readback looks plausible.

Measure each connector independently with redirection off, then compare repeated approved trials below, around and above the crossover. Measure LFE levels and leakage separately, including the return to baseline. No speaker distance adjustment is exposed.

### Optical output

Use these previews only with the corresponding input. Neither opens a PCM device.

```sh
ae7 pcm test digital
ae7 pcm optical ac3 stereo example.spdif
```

The stereo test requires a compatible receiver, an independent digital endpoint with an FL,FR map and consumer audio status without emphasis. Verify receiver mode, lock, two channels, rate and a low level separately. Only after approval, add `--receiver pcm` after any rate and format, before optional sizes. The apply prompt requires the exact terminal response `APPLY PCM`. The test temporarily enables the playback switch if needed and verifies its return. Active mirroring blocks the test and digital probe. Recheck decoder indications and channel placement independently.

For encoded inspection select `stereo` or `5.1` and supply an existing regular file of 1–312 complete contiguous 6144-byte IEC 61937 bursts (maximum 1,916,928 bytes, 9.984 seconds). The implemented subset is little-endian 16-bit carrier words, 48 kHz AC-3, bitstream ID 8, main service, constant bitrate and layout. The parser checks both error-detection regions, lengths, ordering, flags and zero padding. Gaps, pause bursts, other codecs and mixed streams are rejected. It checks structure without decoding the compressed audio. The raw PCM commands reject recognizable carrier preambles at aligned offsets. Only use explicitly identified PCM with those commands.

**Encoded transmission is unavailable in the normal build.** The receiver interface reports unconfirmed. No CLI argument, saved review or environment variable can qualify a decoder. Optical tests require fresh terminal confirmation. Future validation needs separately approved stereo results first, independent decoder feedback and a safely attenuated receiver. Record exact receiver, lock, mode, channel identity and return state. Do not connect compressed data to an unconfirmed path.

The second test executable links both simulated sound interfaces and a simulated decoder. It never ships. `make test` uses stored silent vectors. With FFmpeg, GStreamer and liba52 already present, `python3 tests/optical_vectors.py` independently regenerates the carrier and decodes the silent payload in memory. It sends no signal to a sound device. These tools are optional and external to the native build.

### Named inputs and recordings

Only `pcm record` saves captured samples. These are previews.

```sh
ae7 pcm meter sb1521-built-in 48000 S16_LE 48000
ae7 pcm meter monitor 48000 S32_LE 24000
ae7 pcm record line take.raw 48000 S32_LE 48000
```

Choose `mic` (card), `sb1521-built-in`, `sb1521-3.5` (the **outer** mic socket), `sb1521-6.3`, `headset`, `line` or `monitor`. The first five declare an intended source and require the driver's Microphone selection. Headset compatibility remains unknown. Line requires Line In. Monitor uses the separate What U Hear capture endpoint. Verify each source by stimulus with others quiet, then exclusion and leakage tests. The CLI neither changes input nor enables feedback. Check mute, levels, boost, VoiceFX and input processing first. Active Voice Focus with invalid Wedge Angle blocks the operation.

Supply an exact rate and S16_LE or S32_LE, then a count of at least one frame and at most ten seconds of frames. Optional `--period N --buffer N` follows. A capture request displays the duration as frames divided by rate, the interleaved slot order and the memory or file destination. Per-slot peak, zero count and exact positive or negative full-scale count are digital summaries. A full-scale sample alone cannot establish analog clipping. Avoid sharing recordings and terminal reviews containing private paths.

Recording requires a fresh terminal confirmation, even for monitor audio. Saved reviews are unavailable for recording and source-file playback. An existing name (including a dangling link), changed directory or stale control blocks output. Capture is first buffered in memory. A canceled or failed transfer produces no file. After a successful transfer the CLI creates a new headerless little-endian stereo file with mode 0600 subject to umask. Each frame holds two signed samples in ALSA slot order. Retain the reported rate, format, mapping and frame count separately. No WAV header, metadata or hidden sidecar is added.

A write, sync or close error can leave an incomplete private file. A late interruption can arrive while the complete recording is being written. Read the diagnostic and inspect the file before trying another name. The CLI never unlinks an output name during cleanup. Keep the destination directory stable. The program cannot protect a file from later edits or guarantee survival of a power loss.

### Analog loopback

`ae7 pcm measure line left uncalibrated idle` previews one second of 48 kHz S16_LE analog duplex. Choose `left` or `right`, a measured external delay from 0 to 4800 frames or `uncalibrated`, and `idle` or `loaded` for the actual test workload. The label does not create or verify a workload. Optional period and buffer arguments follow. No recording or profile is created. This command neither selects an input nor enables monitoring.

Before any live trial obtain separate approval for playback and capture. Disconnect headphones. Use a verified attenuated analog loopback and exclude other sources. Check manual stereo Speakers, Line In, both master processing switches off, inactive boost, attenuated Master, known output and input dB scales, no mute and no positive gain. The review identifies blocked prerequisites. Rechecking mixer state cannot prove physical routing or DSP bypass.

The known sequence has 511 samples at peak 32/32768 in only the selected slot. Copies begin at frames 4800, 16800 and 28800. Capture starts first. Capture frames already read plus synchronized queued frames bracket the first accepted playback write. A start beyond one buffer, a reversed bracket or a width above 16 frames invalidates the run. Every search covers 0 through 4800 frames beyond the early edge. The longest allowed start and lag leave at least 5697 frames after the last marker. The CLI reports the three offsets, median, spread, bracket width, score and XRUN count. Timing is referenced to application submission, with one-frame analysis resolution. Converter timing and the cable's actual delay remain external measurements.

An uncalibrated run reports raw delay only. To establish the external contribution, measure the same loopback fixture and reference chain independently at the same rate, level, channel and load. Retain the instrument limits, repetitions, spread and uncertainty separately. Pass only the measured whole-frame contribution. The adjusted point uses the median and early edge. The interval includes the three lags and the start bracket. It excludes the analyzer's own uncertainty. Never use a guessed subtraction. A negative lower bound aborts.

Before comparing buffer sizes, predeclare ten one-second trials per channel and workload at each exact pair in order 128/512, 64/256, 32/128. Record CPU load, scheduling, cable, source and all DSP and gain settings. Stop at a failed baseline. Require all 48000 frames each way, no XRUN, no timing rejection and a repeatable clean signal on every trial. Compare median and spread across trials, account for overlapping uncertainty and retain the larger qualified size on an unresolved tie. Synthetic runs do not qualify any hardware setting. Longer sustained transfer tests remain necessary.

### EQ profiles

Run `./build/ae7 profile save-eq my-eq.json` to create a new file. Saving uses read-only hardware access and refuses to overwrite an existing file. The version 1 format contains model `SB1800` and ten integers in `bands`, ordered from EQ Band0 through EQ Band9. Each uses the driver's raw 0 to 48 range. A profile captures the readable band controls. Verify audible behavior separately, especially after a preset change.

Run `./build/ae7 profile load-eq my-eq.json` for a preview. Input must be a regular JSON file of at most 4096 bytes. Stop playback and lower levels before applying an approved change. Use `--restore --apply` for a temporary check or `--apply` to leave the band values in place. The tool writes only differing bands, verifies readback and attempts conditional rollback if a write fails. It leaves the preset, EQ switch and output effects switch alone. Check those separately if the EQ appears inactive.

New profile files request mode `0600`, subject to a stricter umask. The CLI checks owner and mode on the newly opened descriptor and never overwrites an existing destination. A failed write or close can leave an incomplete private file. Inspect it locally before choosing a new name.

For a separate v2 profile, run `ae7 profile save-listening PURPOSE NEW_FILE`. Choose `music`, `gaming`, `film` or `monitoring`. The purpose labels the comparison. All four store the current ten raw bands plus Equalizer, OutFX and Surround switches. None selects a gain, source or preset. Use `ae7 profile load-listening FILE` for preview. Insert `--renderer card` before any `--restore` when the profile activates both OutFX and Surround. Use `--renderer external` for externally spatialized material with card surround inactive. The default declaration is `none`. Use `ae7 profile migrate-eq OLD_FILE PURPOSE NEW_FILE` to copy v1 bands with the current three switch settings. Migration leaves the mixer and source file unchanged. Keep equipment notes separate.

### Constrained review

File playback, recording, optical bursts and digital playback tests require terminal confirmation. For an eligible preview, append `--save-review NEW_FILE` after the command's ordinary options. For example, `ae7 route headphones --restore --save-review trial.json` creates a private version 2 comparison record. It binds the CLI release, rendered review, resolved defaults, device identity, settings and restoration scope. A v1 review must be regenerated and inspected. This change does not change v1 EQ or v2 listening profiles. Inspect it locally. The file can contain file names and profile settings. Keep it private.

A later request can append `--expect FILE --apply` in place of the save option. The CLI compares the freshly resolved operation and metadata with the complete file. A mismatch aborts. This mode accepts a piped answer but requires the exact displayed confirmation including a new random challenge. An authorized controller should independently check the review and send the complete answer line once. Never feed a saved answer to the prompt. The file is checked again after confirmation. An unconstrained request still requires a terminal. No file is loaded automatically.

### Automated and isolation checks

Run `make test` and `make lint` without hardware. The Linux fixture redirects sysfs and sound-device operations at the OS boundary. The PCM transfer tests replace libasound stream calls in the test process only. The public CLI tests pass real fixture output to both kernel checker programs. The checker suites also use targeted text inputs. They can pass while the stock driver exhibits the defects.

Use synthetic files for offline analysis checks. Compare the public summary with independent integer counts and high-precision logarithms. Verify [exact energy](audio/engineering.md#arithmetic) separately with the test executable. A device-free trace must reject even attempted sound device access, service connections, child execution and unexpected writes. Keep this check separate from the read-only status trace, which requires a control open.

Run `make test-quality` on a device-free host for additional synthetic tests. The [continuous reconstruction checks](performance.md#reconstruction-cost) separate calculation error from a change in waveform model. The [duplex tests](performance.md#duplex-service) compare two temporary executables linked to simulated devices. Keep the timing, queue bounds, interruption cases and costs with their exact test builds. None enables a command or grants live access. The [dry-plan test](performance.md#review-and-startup) uses only generated material. It checks a changed graph and final sample after simulated negotiation, counts accepted bytes on cancellation and retains simultaneous drop and close errors. The same test uses an isolated pseudo-terminal. It rejects a static or previous reply, EOF and expiry before or during transfer. It checks that the challenge stays out of redirected output.

For the optional [linked comparison](performance.md#reproducing-linked-tests), build `make build/version.blood build/ae7` first. Run `BLOOD_JOBS=2 python3 -B tests/fixture_builds.py` on a device-free account with working bubblewrap. It requires matching files with symbols from two private builds of each of six test programs. The sixth checks permission between partial reads. Use `python3 -B tests/authority.py -v` to exercise simulated short reads, interrupts and cleanup independently. Add `--runs 30` for paired simulated transfers. If private namespaces are unavailable, leave the check pending. This does not replace independent builds of the packaged programs.

For a checkout-only comparison, `python3 -B tests/quality_matrix.py --measure` generates all its own inputs in temporary storage after `make build/ae7`. It pairs each CLI result with a temporary energy probe, compares counts and digital levels and writes one numerical report to stdout. Save only the generated test report if needed. The procedure in `docs/specs/audio-quality/analysis-grid.md` shows how to check it with independent executable hashes.

Run `BLOOD_JOBS=2 make test-quality-packages` separately on a device-free host with the [package tools](../packaging/README.md). The checkout tests join a synthetic native ledger to both temporary archives and the file analysis results. They install nothing. The checkout procedure in `docs/specs/audio-quality/distribution.md` uses a separately reviewed manifest and the real ledger. Keep the [strict qualification checks](#release-evidence) for both programs.

On a host with normal ALSA read access, `make isolation` checks the linked libraries and negative desktop connection when wpctl is available. It separately traces `status --watch 100` and `status --levels --watch 100` with a private home and runtime directory. It rejects unrelated or writable device opens, locks, mixer changes, subprocesses and network calls. Only the levels watch may read TLVs on the verified control descriptor. This check requires a converted playback level. See the [measured counts](compatibility.md#read-only-diagnostics). An installation without desktop audio packages remains a separate test.

`make isolation-previews` performs an additional read-only host check of individual route, profile and PCM previews. It traces each exact command, permits one no-follow open of the selected source when required and compares complete ordinary status before and after. It never appends an apply option. A differing final snapshot fails verification and prints a bounded, escaped diff. Keep that evidence even if a later run passes. Offline trace checks can add `--snapshots BEFORE AFTER` to compare a matching pair from the same card.

`make isolation-fixtures` is a separate optional Linux check using the existing `bwrap` and `strace` tools. It hides sysfs, sound devices, desktop sockets, the network and user files. Only the test directory, build directory and system runtime are mounted read-only. The harness refuses visible sound devices or sound sysfs. It audits the actual CLI syscalls, checks simulated ALSA logs for exact commands, control changes, sample counts and closure, and exercises both preview and in-process confirmation. Each invocation starts a fresh simulated device. Its reset cannot demonstrate recovery. The same-process control journal and readback tests provide that evidence. Checks include exact source reopens for EQ and listening profiles, PCM files and preframed optical data, along with per-direction stream closure.

The analyzer part of this check runs the full 26-file grid, an inherited signal mask and eight refusals. The filtered trace must show the intended source offsets, cancellation reads, descriptor closes and signal mask restoration before output. Compare each summary or refusal as well as the trace. The separate `make test-analysis` cases include a redirected output file limited to one byte short. A failed process can still leave an apparently complete JSON object. Check the newline and exit status before using it.

See [fixture cost measurements](performance.md) for matched subprocess benchmarks in an environment without sound devices.

Run `make reproducible` for two native builds with independent caches and `make test-package` for the Debian archive. Add `make test-desktop test-desktop-package` and `make reproducible-desktop` for the optional component. These checks use temporary trees and do not install software. The [package guide](../packaging/README.md) describes the separate disposable rehearsal.

### Release evidence

From the development checkout run `make qualification` for the CLI or `make qualification-desktop` for the adapter. These reports identify missing cells. To require complete evidence, select the exact archive and executable and use the checker's strict mode. For example, after a local CLI build, use

```sh
version=$(dpkg-parsechangelog -lpackaging/debian/changelog -S Version)
python3 -B tests/qualification.py cli --binary build/ae7 \
  --archive "build/ae7-linux_${version}_amd64.deb" --require --json
```

Schema 2 release qualification rows require `additional_routes`, a sorted, duplicate-free array of CLI route names or `[]` for the base scope or adapter. Declare the intended scope on pending release rows before qualification. For the same executable and archive, the checker requires the union of those declarations across real platform environments. Every release decision must cover the full union. Schema 1 observations remain readable, but old release decisions lack this declaration. `--include optical-pcm` can expand the comparison without changing the records. Omitting it cannot shrink a recorded claim. `--help` lists the possible additions. Report mode returns zero for a valid inventory, even with gaps. Strict mode returns one for missing results. Invalid evidence returns two. Record each observation in `docs/specs/qualification.json` only after verifying the test. The checker validates fields, artifact digests and local evidence references. Review the underlying observations independently. A populated matrix supplies no permission to publish.

## Read-only checks

### 1. Identify the card

```bash
lspci -nnk -d 1102:0010
grep -H '^Codec:' /proc/asound/card*/codec*
grep 'CA0132' /proc/asound/pcm
journalctl -k -b --no-pager -o cat -g 'ca0132.*DSP'
```

Look for subsystem `1102:0081`, the AE-7 codec, analog playback/capture and digital playback. A boot message saying the DSP is running establishes initialization. A restricted or empty journal leaves its state unknown. If no matching PCI device appears, check card identification before changing mixer settings.

### 2. Read the hardware and mixer directly

Use `-l` (lowercase L) to list hardware only. These commands are independent of the desktop. Some ALSA utilities open control handles with write access while querying them. These listing and query operations do not set mixer values.

```bash
aplay -l
arecord -l
```

On the test machine the analog device appears in both lists. The digital output appears under playback and “What U Hear” appears under capture. Use your own card and device numbers.

The next example uses the ALSA ID `Creative`. First confirm that its `cardN` matches the AE-7 codec from step 1. For a different ID, read `/proc/asound/cardN/id` for the matching card and substitute that ID in the commands.

```bash
realpath -e /proc/asound/Creative
```

```bash
(
  card=$(realpath -e /proc/asound/Creative) || exit "$?"
  index=${card##*/card}
  case "$index" in
    ''|*[!0-9]*)
      echo "Invalid ALSA card path" >&2
      exit 1
      ;;
  esac
  for control in 'Output Select' 'Input Source' 'Surround Channel Config' \
    'HP/Speaker Auto Detect Playback Switch' 'IEC958 Playback Switch' \
    'AE-5: Headphone Gain' 'Enable OutFX Playback Switch'
  do
    timeout 5s amixer -D "hw:$index" cget "name=$control" || {
      rc=$?
      printf 'Could not read %s on hw:%s (exit %s)\n' "$control" "$index" "$rc" >&2
      exit "$rc"
    }
  done
)
```

For an enum, read the `Item` matching the numeric `values` field. For instance, the observed card listed `Speakers` and `Headphone` under `Output Select`. A headphone port marked unavailable, an auto-detect switch and the selected output are three separate observations. Avoid assuming any one of them proves which jack is sounding.

### 3. Optional desktop comparison

Skip this section on an ALSA-only system. In a running PipeWire session use a single, trusted [pw-dump snapshot](https://docs.pipewire.org/page_man_pw-dump_1.html). Build and run from the checkout in Bash or Zsh.

```sh
make desktop
set -o pipefail
pw-dump --no-colors | ./build/ae7-desktop --compare
```

When normal hardware read access and strace are available, run `pw-dump --no-colors | make isolation-desktop` following the build. This traces the comparison executable with private desktop paths. The external producer still needs the running session. The comparison checks ALSA status with levels before and after in this test. The ordinary comparison reads native controls once. Neither command changes desktop defaults.

Keep the graph private. It can include client names and media paths. The adapter limits the input to 2 MiB, two seconds and 4096 objects. Active links count direct connections to stream nodes, which can include multiple links per application. Unmapped or ambiguous label comparisons are unknown. A stale graph, a label mismatch or an inactive link requires independent investigation.

For manual cross-checks, review these listings locally. A missing session has no bearing on whether the kernel sees the AE-7.

```bash
wpctl status -n
pactl list cards
pactl list sinks
pactl list sources
```

Match the PCI address from `lspci` to the desktop card. Check its **active profile**, the sink and source **active ports**, and whether the application actually uses those nodes. A sink plays sound. A source supplies audio for capture. A monitor of a sink is a separate source from a microphone.

## Troubleshooting

| Symptom | First thing to isolate |
| --- | --- |
| Playback goes to a different device | Check the explicit ALSA device. On a desktop, compare the application target and default sink. |
| Speakers work but headphones are silent | Check the dedicated headphone connection, module knob, output selection and port availability. |
| Microphone is silent or the input says Line In | Compare the shared jack, `Input Source`, capture mute and boost. Check the desktop source separately if present. |
| Only front speakers play | Verify the negotiated channel count, test signal, card speaker layout and three analog cables. Check the desktop profile if used. |
| Optical receiver reports stereo | Identify whether the source is stereo PCM, a compressed stream or a live encoder. |
| A direct stream is busy | Note the affected direction. Close the test, leave the current client running and keep control queries available. |
| A mixer query fails | Record the exact control and error. Distinguish an absent control from missing permissions or a disconnected card. |

## Physical tests to run with an operator

These checks require equipment and may change routing. Use the [compatibility matrix](compatibility.md) for the results already observed. Every additional path needs its own listening or measurement evidence. Run each applicable path first with a native ALSA client, then separately with a desktop client if available. Note the ALSA device, mutes, levels, gain, effects and any desktop routing settings. Stop playback, lower volume at both ends and keep headphones off your ears when switching. Use the lowest suitable gain. Avoid monitoring a live mic through nearby speakers.

Follow [Creative’s connection diagram](https://files.creative.com/manualdn/Manuals/TSD/14188/7g41NgsIQX/SB%20AE-7%20-%20Quick%20Start%20Guide.pdf#page=1). For the SB1521, connect both leads to the card's headphone and mic/line jacks. The speaker front output is a different jack. Test the 3.5 mm and 6.3 mm sockets separately. Creative gives the 6.3 mm microphone input priority when both are occupied.

| Path | Procedure | Pass condition |
| --- | --- | --- |
| Stereo | Use a quiet left/right identification signal through the front speaker output. | Only the named speaker sounds, with no swapped channels. |
| Headphones | Compare direct connection with each SB1521 headphone socket. Turn the knob slowly from minimum. Switch back to speakers. | Left and right remain distinct, the knob changes level and the inactive output stays quiet. |
| Mic and line | Use a local input meter. Try the built-in mic, each external mic input individually, then a known line source in line mode. | Only the intended source drives the meter, mute works and the signal does not clip. No recording needs to be shared. |
| Analog 5.1 | Connect front, rear and center/subwoofer pairs. Use separate front left, front right, rear left, rear right, center and low-frequency signals. Disable upmixing for the test. | Identify each channel at the correct physical output. Check bass management before blaming a crossover or subwoofer. |
| Optical PCM | Use a compatible receiver at low volume and stereo PCM. | Receiver reports PCM, holds lock and reproduces both channels cleanly. |
| Optical passthrough | Use a known encoded test stream with a player and receiver that explicitly support its format. | Receiver reports the expected codec and maps the channels correctly. |
| Optical live encoding | If available, send separate channel signals through the ALSA A52 encoder to a compatible receiver. | Receiver reports AC-3 and each channel reaches its intended output. |
| Effects and capture | Compare one effect at a time, then turn it back off. Test monitor capture separately with a known local signal. | The intended path changes and returns to baseline. Monitor and mic signals remain distinguishable. |
| Recovery | Repeat after idle, suspend/resume, cold boot and switching away and back. Test with another audio device present. | No dropouts, channel swaps or unexpected gain changes. Unrelated routes and defaults stay intact. |

For digital tests, use equipment that can decode the selected format. Stop on unexpected noise. Never send a compressed bitstream to a PCM-only output. Restore the original setup and verify the before/after values, including other audio devices.

## Software acceptance tests

Use public commands. Keep hardware tests separate from automated fixture results.

- On an ALSA-only installation, build and run the core with no PipeWire, PulseAudio or WirePlumber packages. Verify card discovery, control reads, explicit routing, busy-stream handling and the physical paths independently.
- Separately isolate a process from desktop audio sockets on a running desktop. Verify the desktop client cannot connect. Inspect the native executable’s linked libraries and trace device opens, socket connections and control writes. Require only read-only control opens on the selected card for `ae7 status`. Opening any PCM stream during status fails this test.
- With a desktop session running, repeat the route tests and check for concurrent changes to the same mixer control. Verify the core remains functional without the optional component.
- Test no card, a different subsystem with the same PCI device ID, multiple matches, renumbered devices and missing or malformed identity data. Require a precise diagnostic and zero writes.
- Exercise permission denial, absent controls, type mismatches, invalid enum values, session loss and timeouts. A failed read must stay unknown.
- Simulate external changes and partial failures at the ALSA or session boundary. Check that a preview has no side effects, a verified transition is repeatable, and rollback never overwrites a newer user choice.
- Run native build, test and lint checks on both target distributions. Use a real AE-7 for the table above. Record unsupported, unavailable and untested features separately.

## Reporting a result

Use one row per route, distribution and audio stack. A profile appearing in a list only establishes discovery. Omit hostnames, usernames, serial numbers, raw logs, application history and recordings.

| OS and kernel | Audio stack versions | Card subsystem and connection | ALSA device, mixer and optional profile | Expected and actual result | Restored? |
| --- | --- | --- | --- | --- | --- |
| _Fill in_ | _Fill in_ | _Fill in_ | _Fill in_ | _Pass, fail or untested with reason_ | _Yes, no or unchanged_ |
