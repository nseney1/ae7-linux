# AE-7 support plan

**Goal.** Let a user choose headphones, speakers, or an optical receiver, understand what the microphone is using, and return to the previous configuration. Target stock Linux Mint 22.3 and Ubuntu 24.04 LTS on x86-64 first. Verify each installation separately.

## Native ALSA architecture

The Blood CLI and a future desktop panel share one core. It talks to the existing Linux driver through `libasound`. The card controls, direct audio tests and diagnostics must work without any desktop sound server installed. Ordinary applications can keep using their own audio stack.

```text
Blood CLI or panel
    ├─ ALSA control API ─────► mixer, routing, jack state, stream inventory
    ├─ ALSA PCM API ─────────► explicit playback or capture tests only
    └─ optional integration ─► desktop application routes and defaults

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

## First implementation

Use [Anomaly’s Blood](https://github.com/anomalyco/blood) for the CLI, device matching, validation, state comparison, and later the UI. Pin [Blood 0.0.29](https://github.com/anomalyco/blood/releases/tag/v0.0.29) in the first package manifest. Use the [Blood C interface](https://github.com/anomalyco/blood/blob/dev/docs/guide/ffi.md) and [ALSA control API](https://www.alsa-project.org/alsa-doc/alsa-lib/group___control.html). Keep any C adapter small and specific to ALSA handle lifetime and typed values.

### What the native experiment established

A disposable Blood 0.0.29 build with Clang 19.1.1 used a small C adapter for ALSA handles. In the first trial, resolving the string `Creative` caused read/write control opens even though the final read requested `SND_CTL_READONLY`. No mixer values were written. ALSA’s [name lookup](https://github.com/alsa-project/alsa-lib/blob/master/src/control/cards.c) can [open control devices with write access](https://github.com/alsa-project/alsa-lib/blob/master/src/control/control_hw.c) while matching names.

In the second trial the test harness resolved the numeric card from sysfs and checked the codec. With `wpctl` unable to reach PipeWire in the isolated test environment, the Blood process read `Output Select`, `Input Source` and `Surround Channel Config`. All three matched `amixer`. A system call trace showed only read-only control opens on the selected card, no socket connections, no mixer writes and no PCM opens. Native tests covered a valid enumeration, a missing control and a switch supplied as an enum.

This demonstrates direct reads while the host desktop keeps running. The temporary build did not implement discovery inside Blood, switch outputs, open audio streams or test a machine with the desktop packages removed.

### 1. Identify the hardware without opening a stream

Proposed command `ae7 status`. It must work at a text console with normal sound device permissions.

1. Inspect `/sys/class/sound/cardN/device`. Match both PCI ID pairs and check the codec for the same card. Reject ambiguous matches and malformed data. Re-resolve the numeric index after boot or device changes.
2. Open the [ALSA control device](https://www.alsa-project.org/alsa-doc/alsa-lib/control_plugins.html) `hw:N` with `SND_CTL_READONLY`. Verify `snd_ctl_type` is `SND_CTL_TYPE_HW` and recheck card identity. Do not fall back to `default`.
3. Discover controls through `snd_ctl_elem_list`, `snd_ctl_elem_info` and `snd_ctl_elem_read`. Match interface, name, index, device and subdevice. Read type, range, enum labels and access flags at runtime. Never persist numeric control IDs.
4. List playback and capture by direction using [`snd_ctl_pcm_next_device` and `snd_ctl_pcm_info`](https://github.com/alsa-project/alsa-lib/blob/master/include/control.h). Show availability as a snapshot. Report inaccessible controls and preserve the ALSA error. Close every handle on success or failure.
5. Support a bounded watch for control changes with `snd_ctl_subscribe_events`, `snd_ctl_wait` and `snd_ctl_read`. A timeout is distinct from disconnection. Recheck the device after suspend or replacement.

**Exit test.** Match the [independent checks](testing.md) with no audio session. Require zero writes, PCM opens and desktop connections. Verify card renumbering, missing permissions, absent controls and a busy capture device.

### 2. Control the card directly

Proposed command `ae7 route`. Preview changes by default. After confirmation, revalidate the hardware and selected control metadata, then open a separate writable handle for the operation. Use `snd_ctl_elem_write` only for planned changes. Read back every value.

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

- **Stereo PCM** requires left and right confirmation at the receiver.
- **Encoded passthrough** uses an already encoded stream, a compatible player and a receiver that reports the expected format.
- **Live AC-3 encoding** uses a separate software path where available. Test [ALSA’s A52 encoder](https://github.com/alsa-project/alsa-plugins/blob/master/doc/a52.txt) without a desktop profile. Verify receiver decoding and each channel.

Optical 5.1 requires an encoded format here. A profile name cannot establish vendor encoder support or simultaneous analog and digital output.

### 4. Add controls, then a desktop panel

Discover `AE-5: Headphone Gain` and `AE-5: Sound Filter` by their actual ALSA labels on the AE-7. Test effects enable switches, EQ, bass redirection, microphone processing and monitoring one at a time. Offer only verified controls. Leave high-rate Direct Mode, proprietary effects parity and hardware encoding unverified until separately demonstrated.

After the CLI passes the [hardware matrix](testing.md), reuse its logic in a desktop panel. Test a user-installed build before packaging a removable Debian package. Keep device-specific settings opt-in. Exercise a clean install, upgrade, removal and restoration on both target distributions.

### 5. Integrate where it helps

- **Native profiles.** Evaluate an AE-7-specific [ALSA Use Case Manager](https://www.alsa-project.org/alsa-doc/alsa-lib/group__ucm.html) profile after verifying the physical routes. Check the [upstream profiles](https://github.com/alsa-project/alsa-ucm-conf) first. Keep this optional and match narrowly so other HDA cards retain their configuration.
- **Optional desktop integration.** A separately loaded component can compare [PipeWire and WirePlumber](https://pipewire.pages.freedesktop.org/wireplumber/daemon/configuration/alsa.html) ports, profiles and application targets with the hardware state. [Desktop mixer paths](https://github.com/PipeWire/pipewire/blob/1.0.5/spa/plugins/alsa/mixer/paths/analog-output.conf.common#L182-L192) can also set `Output Select`. Pick a single owner for each change, then verify the result. Losing the desktop connection must leave native controls usable.

## When to work on the kernel

If direct ALSA works and desktop routing fails, isolate the session profile, ports and policy first. If the same fault occurs through ALSA on a known-good cable and direct card jack, reproduce it across distribution kernels. Record the exact versions, DSP status and minimal steps. Compare the matching distribution source with upstream before proposing an AE-7-specific fix. Keep any Linux patches in the [kernel’s contribution and licensing process](https://docs.kernel.org/process/license-rules.html).

Hardware observations and source review on 2026-12-31 UTC began at 20:41. Native isolation was checked at 21:04. The linked upstream versions provide a reference for comparison with distribution builds.
