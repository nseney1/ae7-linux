# AE-7 support plan

**Goal.** Let a user choose headphones, speakers, or an optical receiver, understand what the microphone is using, and return to the previous configuration. Target stock Linux Mint 22.3 and Ubuntu 24.04 LTS on x86-64 first. Verify each installation separately.

## Native ALSA architecture

The Blood CLI calls the native core directly. A future desktop panel will use the same interfaces. It talks to the existing Linux driver through `libasound`. The card controls, direct audio tests and diagnostics must work without any desktop sound server installed. Ordinary applications can keep using their own audio stack.

```text
Blood CLI or panel
    ├─ ALSA control API ─────► mixer, routing, jack state, stream inventory
    └─ ALSA PCM API ─────────► explicit playback or capture tests only

Optional Blood comparison ◄── PipeWire snapshot on standard input + read-only ALSA

Linux HDA + CA0132 ─► AE-7 (SB1800)
                       ├─ headphone out ─► SB1521 knob and headphones
                       ◄─ mic/line jack ── SB1521 microphone or line source
                       ├─ analog outs ───► front, rear, center/subwoofer
                       └─ optical out ───► S/PDIF receiver
```

Keep the core free of shell commands, desktop libraries and background services. The only audio library it needs is ALSA. Select explicit hardware interfaces because the ALSA `default` device can lead to a sound server. The native option controls the card without taking over unrelated applications.

## Hardware baseline

Read-only observations on Linux Mint 22.3, kernel `7.0.0-56-generic`, PipeWire 1.0.5, WirePlumber 0.4.17 and ALSA library 1.2.11. These are observations on one installation.

| Layer | Observed | Implication |
| --- | --- | --- |
| PCI | Device `1102:0010`, subsystem `1102:0081`, bound to `snd_hda_intel` | Check both pairs. The [kernel table](https://github.com/torvalds/linux/blob/v7.0/sound/hda/codecs/ca0132.c#L1243-L1248) assigns the subsystem to `QUIRK_AE7`. |
| Codec | `0x11020011`, Creative Sound Blaster AE-7, `snd_hda_codec_ca0132` | Check the codec and controls on the same physical card. |
| Firmware | Boot log reported the DSP running | [Linux 7.0 selects](https://github.com/torvalds/linux/blob/v7.0/sound/hda/codecs/ca0132.c#L7990-L8039) `ctefx.bin` for this model. A missing `ctefx-desktop.bin` alone is no reason to replace anything. |
| ALSA streams | Analog playback and capture, digital playback, “What U Hear” capture | Keep monitor capture separate from microphone input. |
| Desktop | Analog stereo duplex active, analog 5.1 and digital profiles listed | These profiles still need physical tests. |

The desktop called the active input **Line In** while ALSA reported **Microphone**. It also reported the mic and headphone ports unavailable. The wiring and signal were unverified. Show the disagreement and test a known source before inferring a fault.

## Implementation and acceptance

[Blood 0.0.29](https://github.com/anomalyco/blood/releases/tag/v0.0.29) is pinned in `package.blood`. The Linux x86-64 core uses Blood extern services for the native ABI. The only C sources are test fixtures. Blood handles discovery, validation, snapshots and transfer logic. Production uses no shell or desktop API.

| Milestone | Acceptance evidence | Current limit |
| --- | --- | --- |
| Discovery | Match PCI pairs, HDA codec and ALSA identity. Compare independent queries, trace read-only status, test event and failure paths. | Mint live scan and timeout passed. Event delivery and disconnect exercised on fixtures. |
| Routing | Preview, lock, read back, detect conflicts and conditionally restore. Verify direct and module signal paths. | Master switch and temporary Headphone readback passed. SB1521 3.5 mm listening passed. Other paths need operator tests. |
| PCM | Configure exact combinations, handle occupied devices, transfer frames and confirm physical channel mapping and quality. | [Analog input transfer and small-buffer duplex configuration passed](compatibility.md). Simultaneous transfer and monitor capture remain fixture-only. |
| DSP | Preserve raw observations and verify each effect through controlled signal comparison. | Typed playback comparisons, EQ and listening profiles exercised on fixtures. Processing parity remains unverified. |
| Kernel | Direct reproduction, matching source and upstream comparison, patch and regression checks, then patched kernel validation. | Two candidates apply independently and together. Four module variants [linked in a temporary tree](kernel.md#repeating-the-isolated-link-check). Test boots remain pending. |
| Desktop comparison | Match one desktop graph to the independently discovered card, state and endpoints. | One Mint snapshot and isolated comparison. Physical input route unresolved. No policy changes. |
| Panel | Share the qualified native core, support configuration, effects, profiles and recovery. | Pending hardware matrix. |
| Distribution | Reproduce the native binary and package, install, upgrade, remove, exercise suspend and boot on both distributions. | Local clean builds, archive comparison and extraction tested. System changes pending. |

### Native boundaries

- `discovery.blood` reads PCI uevents and the card ID under `/sys/class/sound`. It matches `hdaudioC<n>D<m>` under `/sys/bus/hdaudio/devices` by card, codec vendor ID, subsystem and driver. The PCI address and ALSA ID are part of every recheck.
- `alsa.blood` creates a process-local `type hw` definition with a numeric card via `snd_config_load_string` and `snd_ctl_open_lconf`. No external configuration or named-card search is needed. ALSA pointers and C longs use the Linux x86-64 ABI. Every successful allocation has an owning scope.
- `mixer.blood` reads full ALSA keys and clears transient numeric IDs before every enum lookup. Transactional reads check access and ownership from that same fresh result. Invalid Boolean values remain visible and block changes. Status shows raw values, including outliers, read and write flags, enum labels, integer bounds and IEC958 channel-status bytes. An inactive or unreadable control stays unknown. An ALSA query failure names the operation and returns a failing exit status.
- `levels.blood` uses the full key, readable TLV flag and signed ALSA conversions for opt-in dB reporting. It checks the observation again after conversion. Raw status rows remain suitable for both kernel checkers.
- `status.blood` inventories endpoint direction and free subdevices through the control handle. The bounded watch subscribes before its snapshot, polls the single hardware descriptor and calls `snd_ctl_read` once. A simulated bare hangup exposed a loop in the installed `snd_ctl_wait` path. Direct polling distinguishes timeout and disconnection. The printed values are the initial snapshot. Run status again after an event.
- `plan.blood` resolves typed requests against a common snapshot, merges edits by complete element identity and channel, and includes guards for both directions of a transition. Capture and playback dependencies are distinct. A transition requiring a temporary mute remembers separate left and right settings. Mute precedes deactivation and the final unmute follows crossover programming, even for requests in the opposite order. The same planner resolves EQ file imports. It orders Voice Focus and InFX around source changes and checks Wedge Angle before reactivation. The speaker plan checks the [two crossover caches](kernel.md#speaker-crossover-and-delay) at every reload in both directions. Recovery that would re-enable an unsafe state stops and reports the unresolved steps.
- `route.blood` and `review.blood` present one operation for confirmation and recheck it on the read-only handle. `transaction.blood` restricts writes to named mixer controls. It locks affected controls in stable order with a new writable handle and rechecks before writing. It stages layout and manual output before disabling auto selection to avoid activating a stale route. It includes failed write attempts in conditional recovery because a driver may change its cache before returning an error. If a reverse step fails, dependent reactivation stops while independent paths can still recover. Closing the handle releases its locks. A crash or device removal can prevent restoration.
- `reference.blood` associates an operator-selected connector with the shared headphone route. It brackets processing and output changes with Master mute and the exact reviewed unmute. The same element is locked once. Each transition has its own journal position, linked to the previous and next observed state. Both forward and reverse checks validate the applicable state at the current boundary.
- `effects.blood` maps one trial to the same typed intents as routing. It checks a declared renderer, prevents a second spatial stage, guards cached EQ and filter values and binds optional v2 contents before opening a stream. Only a return to the observed mixer state is testable in software.
- `profile.blood` keeps the ten-band v1 EQ format separate from v2 listening profiles. `files.blood` verifies private exclusive creation. `expect.blood` compares canonical v2 review records, including the release and rendered operation, without parsing actions from a file. Loading uses the same transition code as routing. It checks the preset and processing switches for changes alongside the playback controls. The [driver's preset setter](https://github.com/torvalds/linux/blob/v7.0/sound/hda/codecs/ca0132.c#L6152-L6182) writes DSP parameters separately. A band snapshot cannot establish the effective response.
- `pcm.blood` opens only an explicit numeric hardware endpoint using `snd_pcm_open_lconf`. It checks the PCM card, type, device, sole subdevice, direction and name on open and after negotiation. The [kernel info fields](https://github.com/torvalds/linux/blob/v7.0/sound/core/pcm_native.c#L220-L240) distinguish the subdevice index and count from transient availability. Requiring a single subdevice prevents applying a map from a different substream. Format, interleaved access, rate, channels, period and buffer are negotiated together and checked by readback. `format.blood` validates width, reports significant bits and subformat separately and resolves channel positions via the numeric hardware control. `signal.blood` stores fades and at most one phase repetition per tone, reconstructs the steady segment in contiguous spans and retains short-write tails in one interleaved block. `samples.blood` keeps one immutable stereo snapshot and compares a second read in bounded chunks. Its signed capture statistics use four stereo frames per group and an explicit tail for each partial read. `audio.blood` handles bounded nonblocking samples. `ready.blood` waits for ALSA, control and cancellation events together. It uses monotonic nanosecond deadlines, `poll` above 8 ms and `ppoll` for shorter waits. False wakes back off relative to the configured period and buffer. [ALSA event decoding](https://www.alsa-project.org/alsa-doc/alsa-lib/group___p_c_m.html) uses each complete original descriptor array. [Linux PCM poll](https://github.com/torvalds/linux/blob/v7.0/sound/core/pcm_native.c#L3435-L3479) can set POLLERR on completion. This is accepted only for an outstanding drain in SETUP. It stops on an XRUN, disconnect or expired deadline. Transfers reserve their streams and acquire mixer locks before the last comparison. After subscribing to control events, each stream's identity and channel map must still match the accepted layout, including a previously unknown map. The headphone test also switches and restores the route, including on transfer error. `measure.blood` checks the explicit analog loopback route. `marker.blood` generates the known sequence, brackets the start with capture-frame counts and rejects unreliable correlations after the devices close. [Benchmarks](performance.md#cpu-review-on-2027-01-01-utc) cover the rolling energy sum, exact vector dot products, bounded early rejection and experimental scheduling. `cancel.blood` monitors foreground interrupt, hangup and termination signals through Linux signalfd during these operations.
- `speakers.blood` selects one analog slot and a bounded frequency. A single mono template feeds the interleaved block. The other slots remain silent. The speaker planner separates X-Bass and bass redirection, checks both caches and puts an explicit speaker crossover after the output and redirection changes. Unknown or unexpected maps stop isolated tests before mixer changes.
- `recording.blood` distinguishes analog and monitor capture, a declared physical connector, meter-only mode and explicit file output. Recording reserves at most 7,680,000 bytes before stream setup. Each accepted ALSA read advances the destination by its actual byte count. A short read leaves the next write at the first unaccepted frame. After a successful transfer it opens the reviewed directory, compares its identity, creates a private file by basename using `openat`, verifies, writes, syncs, closes and checks the published identity. Only the recording command opts into this buffer. The meter counts zero and full-scale samples per ALSA slot without retaining a signal.
- `optical.blood` and `carrier.blood` keep stereo PCM and inspected AC-3 bursts distinct. Playback reservations, including analog ones, check the IEC958 mirror before opening a stream. Encoded output needs a trusted receiver signal. The production adapter in `receiver.blood` always reports unavailable. Only a separately linked simulated receiver exercises that transfer.
- `main.blood` dispatches `analyze` on the original arguments before any review flags or hardware lookup. `samples.blood` validates the file and owns the bounded snapshot. `analysis.blood` reads that snapshot once with separate exact channel sums and a cancellation check per chunk. The analyzer has only filesystem, interrupt and standard I/O capabilities. It returns through the CLI without entering a transfer path.
- `main.blood` handles CLI dispatch. The package grants filesystem, environment, standard I/O, clock and random capabilities for fresh confirmation challenges. The device code uses libasound FFI and libc polling. Optional desktop diagnostics belong outside the native path.

### What the native experiment established

A disposable Blood 0.0.29 build with Clang 19.1.1 used a small C adapter for ALSA handles. In the first trial, resolving the string `Creative` caused read/write control opens even though the final read requested `SND_CTL_READONLY`. No mixer values were written. ALSA’s [name lookup](https://github.com/alsa-project/alsa-lib/blob/master/src/control/cards.c) can [open control devices with write access](https://github.com/alsa-project/alsa-lib/blob/master/src/control/control_hw.c) while matching names.

In the second trial the test harness resolved the numeric card from sysfs and checked the codec. With `wpctl` unable to reach PipeWire in the isolated test environment, the Blood process read `Output Select`, `Input Source` and `Surround Channel Config`. All three matched `amixer`. A system call trace showed only read-only control opens on the selected card, no socket connections, no mixer writes and no PCM opens. Native tests covered a valid enumeration, a missing control and a switch supplied as an enum.

This demonstrates direct reads while the host desktop keeps running. The temporary build did not implement discovery inside Blood, switch outputs, open audio streams or test a machine with the desktop packages removed.

### 1. Identify the hardware without opening a stream

The command `ae7 status` must work at a text console with normal sound device permissions.

1. Inspect `/sys/class/sound/cardN/device`. Match both PCI ID pairs and check the codec for the same card. Reject ambiguous matches and malformed data. Re-resolve the numeric index after boot or device changes.
2. Open the [ALSA control device](https://www.alsa-project.org/alsa-doc/alsa-lib/control_plugins.html) for the equivalent of `hw:N` with `SND_CTL_READONLY`. Verify `snd_ctl_type` is `SND_CTL_TYPE_HW` and recheck card identity. Do not fall back to `default`.
3. Discover controls through `snd_ctl_elem_list`, `snd_ctl_elem_info` and `snd_ctl_elem_read`. Match interface, name, index, device and subdevice. Read type, range, enum labels and access flags at runtime. Never persist numeric control IDs.
4. List playback and capture by direction using [`snd_ctl_pcm_next_device` and `snd_ctl_pcm_info`](https://github.com/alsa-project/alsa-lib/blob/master/include/control.h). Show availability as a snapshot. Report inaccessible controls and preserve the ALSA error. Close every handle on success or failure.
5. Support a bounded watch for control changes with `snd_ctl_subscribe_events`, `poll` and `snd_ctl_read`. A timeout is distinct from disconnection. Recheck the device after suspend or replacement.

**Exit test.** Match the [independent checks](testing.md) with no audio session. Require zero writes, PCM opens and desktop connections. Verify card renumbering, missing permissions, absent controls and a busy capture device.

### 2. Control the card directly

The command `ae7 route` previews changes by default. After confirmation, revalidate the hardware and selected control metadata, then open a separate writable handle for the operation. Use `snd_ctl_elem_write` only for planned changes. Read back every value.

| User choice | ALSA controls to coordinate | Independent check |
| --- | --- | --- |
| SB1521 or direct headphones | `Output Select` = `Headphone`, auto detection and current gain | Both module sockets and knob work at low volume |
| Stereo speakers | `Output Select` = `Speakers`, `Surround Channel Config` = `2.0` | Left and right reach the front pair |
| 5.1 speakers | `Speakers`, layout `5.1`, channel mutes and bass settings | Six distinct channels reach the intended speakers |
| Mic or line source | `Input Source` = `Microphone` or `Line In`, capture mute and boost | Only the intended signal reaches capture |
| Digital output | IEC958 switch and status, digital PCM identity | Receiver reports the chosen format |

The [driver’s auto detection](https://github.com/torvalds/linux/blob/v7.0/sound/hda/codecs/ca0132.c#L4467-L4517) can override manual selection. Expose it explicitly. Never infer that the SB1521 is attached from a jack flag. Allow a deliberate manual route when detection is unreliable and the physical path has been checked.

**Rollback.** Stop test playback and lower volume before switching. Never increase gain or mic boost automatically. Snapshot only affected controls. If a write fails, restore changes in reverse order when the identity still matches and the current values are still ours. Report partial restoration. If another client changes the route, stop and report the conflict instead of repeatedly overwriting it.

### 3. Test audio without a sound server

Keep [PCM stream access](https://www.alsa-project.org/alsa-doc/alsa-lib/pcm.html) separate and opt-in. On the observed card, device 0 is analog duplex, 1 is digital playback and 2 is monitor capture. Discover this mapping each time. Never open the mic automatically.

- Open the selected `hw:N,D` stream with `SND_PCM_NONBLOCK` for a requested test. Report `-EBUSY` if occupied. Leave other processes, services and global defaults alone.
- Negotiate one combined format, rate and channel configuration with [ALSA hardware parameters](https://www.alsa-project.org/alsa-doc/alsa-lib/group___p_c_m___h_w___params.html). Start with 48 kHz stereo and then verify a six-channel analog configuration. Report the accepted values. Test conversion and mixing separately from raw hardware support.
- Treat [configured plugins](https://www.alsa-project.org/alsa-doc/alsa-lib/pcm_plugins.html) as a distinct path. The [HDA IEC958 configuration](https://github.com/alsa-project/alsa-lib/blob/master/src/conf/cards/HDA-Intel.conf) can change mixer values when opened. Status must never open it just to check availability.

#### Confirm analog and optical output

Test discrete 5.1 through the three analog outputs. Treat these optical cases independently.

- **Stereo PCM** requires a mode-specific review, a verified FL,FR map and independent left and right confirmation at the receiver. The [HDA digital open](https://github.com/torvalds/linux/blob/v7.0/sound/hda/common/codec.c) can remove analog duplication. An active mirror blocks both test and probe.
- **Encoded passthrough** has a separate byte path in `carrier.blood`, `optical.blood` and the guarded transfer loop. The production receiver adapter in `receiver.blood` provides no positive evidence. Only the separately linked test build can exercise this transport.
- **Live AC-3 encoding** uses a separate software path where available. If separately authorized, test [ALSA’s A52 encoder](https://github.com/alsa-project/alsa-plugins/blob/master/doc/a52.txt) without a desktop profile. Verify receiver decoding and each channel.

Optical 5.1 requires an encoded format here. A profile name cannot establish vendor encoder support or simultaneous analog and digital output.

The [IEC 61937-1 framing](https://webstore.iec.ch/en/publication/62828) and [AC-3 transport](https://webstore.iec.ch/en/publication/67665) define the scope. The [public AC-3 transport preview](https://cdn.standards.iteh.ai/sist-preview/22796/1e4b71d8835b42379cfead00b0bd0659/IEC-61937-3-2017.pdf) describes pauses. This implementation only accepts continuous bursts. The [ETSI syncframe specification](https://www.etsi.org/deliver/etsi_ts/102300_102399/102366/01.04.01_60/ts_102366v010401p.pdf) and [FFmpeg 6.1.1 multiplexer](https://github.com/FFmpeg/FFmpeg/blob/n6.1.1/libavformat/spdifenc.c) informed the independent header, length, CRC and byte-order checks. They establish neither complete standards conformance nor hardware support.

On the simulated encoded path the switch starts off. First reserve and configure the exact hardware PCM. Then bind all 176 bytes of the IEC958 value and the consumer mask under lock, set only NONAUDIO and re-prepare before enabling the switch. The [HDA controller](https://github.com/torvalds/linux/blob/v7.0/sound/hda/common/controller.c) consumes the digital control bits during preparation and the [HDA core](https://github.com/torvalds/linux/blob/v7.0/sound/hda/core/device.c) derives the non-PCM stream flag. [Linux prepare](https://github.com/torvalds/linux/blob/v7.0/sound/core/pcm_native.c#L1817-L1882) accepts a configured non-running stream. These are source observations.

Keep the carrier outside sample scaling and metering. Recheck the decoder and channel status at every fragment with preallocated storage, monitor mixer events and stop on loss. Retain short-write tails without crossing a 1536-frame boundary. Close the stream before disabling our temporary switch. Only restore channel status when the complete value, identity and locks still match. The hardware cache cannot verify signals on the optical cable.

### 4. Add controls, then a desktop panel

Discover `AE-5: Headphone Gain` and `AE-5: Sound Filter` by their actual ALSA labels on the AE-7. Test effects enable switches, EQ, bass redirection, microphone processing and monitoring one at a time. Offer only verified controls. Leave high-rate Direct Mode, proprietary effects parity and hardware encoding unverified until separately demonstrated.

After the CLI passes the [hardware matrix](testing.md), reuse its logic in a desktop panel. Test a user-installed build before packaging a removable Debian package. Keep device-specific settings opt-in. Exercise a clean install, upgrade, removal and restoration on both target distributions.

### 5. Integrate where it helps

- **Native profiles.** Evaluate an AE-7-specific [ALSA Use Case Manager](https://www.alsa-project.org/alsa-doc/alsa-lib/group__ucm.html) profile after verifying the physical routes. Check the [upstream profiles](https://github.com/alsa-project/alsa-ucm-conf) first. Keep this optional and match narrowly so other HDA cards retain their configuration.
  - Mint's installed `alsa-ucm-conf` 1.2.10-1ubuntu5.16 includes generic HDA policy. Its HDA syntax version is 6. The inspected [upstream HDA profile](https://github.com/alsa-project/alsa-ucm-conf/blob/master/ucm2/HDA/HDA.conf) used version 10. The [initialization sequence](https://github.com/alsa-project/alsa-ucm-conf/blob/master/ucm2/HDA/init.conf) can set Master playback volume. Inspect source without invoking initialization on the live card. No AE-7 override ships with either package.
- **Optional desktop integration.** The separate `ae7-desktop` process compares [PipeWire and WirePlumber](https://pipewire.pages.freedesktop.org/wireplumber/daemon/configuration/alsa.html) ports, profiles and application targets with the hardware state. [Desktop mixer paths](https://github.com/PipeWire/pipewire/blob/1.0.5/spa/plugins/alsa/mixer/paths/analog-output.conf.common#L182-L192) can also set `Output Select`. Pick a single owner for each change, then verify the result. The producer is the operator's [pw-dump](https://github.com/PipeWire/pipewire/blob/1.0.5/src/tools/pw-dump.c) in an existing session. The adapter accepts a finite snapshot on standard input and shares the native discovery and read-only ALSA routines. It validates the PCI and ALSA identifiers, direction and endpoint before reporting direct stream links. It cannot observe an indirect application route through a filter. Missing input fails only this comparison.

## When to work on the kernel

If direct ALSA works and desktop routing fails, isolate the session profile, ports and policy first. If the same fault occurs through ALSA on a known-good cable and direct card jack, reproduce it across distribution kernels. Record the exact versions, DSP status and minimal steps. Compare the matching distribution source with upstream before proposing an AE-7-specific fix. Keep any Linux patches in the [kernel’s contribution and licensing process](https://docs.kernel.org/process/license-rules.html).

Hardware observations and source review on 2026-12-31 UTC began at 20:41. Native isolation was checked at 21:04. The linked upstream versions provide a reference for comparison with distribution builds.
