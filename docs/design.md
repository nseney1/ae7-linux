# AE-7 support plan

**Goal.** Let a user choose headphones, speakers, or an optical receiver, understand what the microphone is using, and return to the previous configuration. Target stock Linux Mint 22.3 and Ubuntu 24.04 LTS on x86-64 first. Verify each installation separately.

## How a signal reaches the desk

```text
Application
    │
    ▼
PipeWire + WirePlumber     application routing, card profile, active port
    │
    ▼
ALSA + Linux HDA          streams, card controls, codec and DSP initialization
    │
    ▼
AE-7 (SB1800) ── headphone out ────► SB1521 knob and headphone jacks
              ◄─ shared mic/line ─── SB1521 microphone path OR line source
              ├─ three analog outs ► front, rear, center/subwoofer
              └─ optical out ──────► S/PDIF receiver
```

The Blood application will query the desktop session and ALSA controls alongside this path. Applications keep streaming audio through the usual system devices. The initial design needs no resident service, elevated privileges, custom kernel or replacement firmware.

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

A disposable Linux build with Blood 0.0.29 and Clang 19.1.1 called `snd_card_get_index` directly and used a C adapter to open ALSA with `SND_CTL_READONLY`. Reads of `Output Select`, `Input Source` and `Surround Channel Config` matched `amixer`. Native tests covered a readable output mode, a missing element and a switch supplied in place of an enum. This verified the interface on the test machine. The experiment was temporary and used its known ALSA card name. Automatic discovery is still to be built.

### 1. Explain the current route

Proposed command `ae7 status`. Keep it read-only and usable without PipeWire.

1. Enumerate ALSA cards with `snd_card_next`. Resolve each PCI parent through `/sys/class/sound/cardN/device`. Match device, subsystem and codec together. Handle zero or multiple matches explicitly. Never assume a fixed card number or trust a label alone.
2. For a match, open `hw:N` read-only. Use `snd_ctl_elem_list`, `snd_ctl_elem_info` and `snd_ctl_elem_read`. Discover the interface, name, index, type, range, enum labels and access flags at runtime. Close all handles, including on failure. Report failures by element and preserve the ALSA error.
3. Match the same PCI device to its [PipeWire and WirePlumber](https://pipewire.pages.freedesktop.org/wireplumber/daemon/configuration/alsa.html) profile, active ports and defaults. Discover capabilities at runtime because WirePlumber versions differ across distributions. Distinguish the application's target from the system default. Keep session errors separate from missing hardware. Avoid saving device serial numbers, application names or raw dumps.
4. Display the actual values side by side. For example, a valid speaker route can still be silent when an application sends audio to another card. Offer a next check without changing defaults.

**Exit test.** Compare the report with [independent read-only tools](testing.md). Run with a different card order, a missing session and inaccessible controls. No settings change, including on errors.

### 2. Switch analog routes safely

Proposed command `ae7 route` with a preview by default. Make changes only after explicit confirmation. Recheck the target, stop if it changed, and keep a before/after record of the affected controls.

| User choice | Desktop operation | Card state to verify |
| --- | --- | --- |
| SB1521 or direct headphones | Select the analog headphone port if exposed | `Output Select` = `Headphone`, auto detection and current gain |
| Stereo speakers | Select the stereo speaker route | `Output Select` = `Speakers`, `Surround Channel Config` = `2.0` |
| 5.1 speakers | Select the analog 5.1 profile, preserve capture when available | `Speakers`, layout `5.1`, channel mutes and bass settings |
| Module microphone or line source | Choose the matching capture port | `Input Source` = `Microphone` or `Line In`, capture mute and boost |

[PipeWire's mixer path](https://github.com/PipeWire/pipewire/blob/1.0.5/spa/plugins/alsa/mixer/paths/analog-output.conf.common#L182-L192) already maps `Output Select`. Let the session manager change routes first. Re-enumerate nodes after a profile change. Only change a remaining card-specific setting when the preview explicitly includes it. The [driver's auto detection](https://github.com/torvalds/linux/blob/v7.0/sound/hda/codecs/ca0132.c#L4467-L4517) can override manual selection. Never silently toggle it or force an unavailable port.

**Rollback.** Stop playback before switching. Never raise volume, gain or mic boost automatically. Verify each write and wait a bounded time for the session to settle. On a failure, restore the previous profile and ports, then restore only controls changed by this operation if the same device and expected state still exist. Keep a conflicting external change intact. Report any partial restoration and leave unexpected output muted where possible.

### 3. Verify surround and optical output

Test discrete 5.1 through the three analog outputs. Treat these optical cases independently.

- **Stereo PCM** requires left and right confirmation at the receiver.
- **Encoded passthrough** uses an already encoded stream, a compatible player and a receiver that reports the expected format.
- **Live AC-3 encoding** uses a separate software path where available. The observed [IEC958 AC-3 profile](https://github.com/PipeWire/pipewire/blob/1.0.5/spa/plugins/alsa/mixer/profile-sets/default.conf#L167-L185) maps to [ALSA’s A52 encoder](https://github.com/alsa-project/alsa-plugins/blob/master/doc/a52.txt). Verify receiver decoding and each channel independently.

Optical 5.1 requires an encoded format here. A profile name cannot establish vendor encoder support or simultaneous analog and digital output.

### 4. Add controls, then a desktop panel

Discover `AE-5: Headphone Gain` and `AE-5: Sound Filter` by their actual ALSA labels on the AE-7. Test effects enable switches, EQ, bass redirection, microphone processing and monitoring one at a time. Offer only verified controls. Leave high-rate Direct Mode, proprietary effects parity and hardware encoding unverified until separately demonstrated.

After the CLI passes the [hardware matrix](testing.md), reuse its logic in a desktop panel. Test a user-installed build before packaging a removable Debian package. Keep device-specific settings opt-in. Exercise a clean install, upgrade, removal and restoration on both target distributions.

## When to work on the kernel

If direct ALSA works and desktop routing fails, isolate the session profile, ports and policy first. If the same fault occurs through ALSA on a known-good cable and direct card jack, reproduce it across distribution kernels. Record the exact versions, DSP status and minimal steps. Compare the matching distribution source with upstream before proposing an AE-7-specific fix. Keep any Linux patches in the [kernel’s contribution and licensing process](https://docs.kernel.org/process/license-rules.html).

Hardware observations and source review took place on 2026-12-31 between 20:41 and 20:53 UTC. The linked upstream versions provide a reference for comparison with distribution builds.
