# Full implementation plan submitted for review

**Review input P0, 2026-12-31 UTC.** Keep this version for comparison. Follow the [revised plan](implementation_plan.md) for execution once the reviews have been reconciled.

## Goal and baseline

Provide independent native control and audio validation for Creative SB1800 and its analog SB1521 on x86-64 Mint 22.3 and Ubuntu 24.04 LTS. Prioritize the [DT 1990 Pro listening setup](../headphone-quality.md) across music, gaming, film and monitoring. Keep speakers, microphone, line, multichannel and digital paths in scope. Compare with Creative Windows functionality wherever possible, distinguishing results, unknowns and genuine limits.

The local tree based on `e3b6c7a29b71a1d8aaf2be5e5738637c11e56a3d` includes **uncommitted** Blood implementation, tests, documentation, packaging, two kernel candidates and local governance files. Read the working files alongside the [design](../design.md), [tests](../testing.md), [matrix](../compatibility.md) and [kernel notes](../kernel.md). The CLI already has discovery, event watching, routing, EQ files, exact configuration and short tests. The listener heard both channels at 48 kHz S16_LE on the module's 3.5 mm output. Direct 32-bit transfers, SB1521 mic identity, effective DSP behavior, calibrated latency, 5.1 and optical output still need evidence.

## Proposed work

| Step | Proposal | Acceptance |
| --- | --- | --- |
| P1. Native discovery and diagnostics | Retain direct numeric hardware ALSA discovery, strict PCI/codec binding and bounded watch. Show dB gain, effect state, DSP observations and PCM width, alignment and subformat where available. | Hardware status and isolated trace agree. Missing, occupied, swapped and ambiguous hardware get clear diagnostics. No writes, streams or audio server connections during status. |
| P2. Controls and recovery | Extend current preview, lock, apply, verify and reverse rollback to profiles and the panel. Coordinate automatic/manual outputs, channel layouts, gains, input source, mute, per-channel levels, SB1521 and capture paths. | Detect competing edits. Test errors, removal and partial restoration. Preserve unrelated controls. Never raise gain implicitly. |
| P3. Direct streams | Extend bounded Blood PCM playback, capture, metering, monitor and duplex transfers to 24-bit material in S32_LE at supported rates. Compare source-native rates, 88.2 and 96 kHz. Validate 5.1 mapping and S/PDIF PCM, passthrough and available live encoding with receivers. | Exact byte fixtures, configuration and transfer evidence, measured round-trip delay, dropouts and physical channel tests. Distinguish hardware from optional software encoding. |
| P4. Reference and effects | Make a neutral headphone baseline, compare direct and both module sockets under load, characterize EQ, bass, filters, virtual surround, mic processing and delay. Test source-specific profiles and Direct Mode separately. | Level-matched signal and listening evidence by path. Record distortion, noise, frequency response and perceptual results. Never infer bypass from OutFX. |
| P5. Driver work | Reproduce stock gaps with ALSA. Check matching Ubuntu source, upstream and existing Wedge Angle and Input Source candidates. Investigate filter initialization and high-rate support. | Separate GPL-compatible patches with offline regression tests, build checks and approved stock versus patched hardware tests. No userspace workaround for confirmed driver faults. |
| P6. Shared panel | Reuse the Blood core for CLI and a native panel with diagnostics, speaker setup, mixer, effects, profiles, recovery and optional desktop comparison. | Same transition behavior, safe canceled operations, understandable device selection, keyboard operation and independent headless tests. |
| P7. Release | Produce reproducible CLI and panel binaries and Debian packages, optional UCM2 and desktop integrations. | Installation, upgrade, removal, cold boot, suspend/resume, other devices and ALSA-only tests on both distributions. Publish only with permission. |

## Invariants

Use Blood 0.0.29 and Clang 19 with existing libasound FFI and minimal C. Keep native functionality independent of desktop services, GUI and subprocesses. Keep MIT project work separate from kernel licensing. Preserve local changes. Run Aegis before edits and report verified outcomes. Write public failing tests first, mock only external boundaries, and run build, tests, lint, executable and isolation checks. Keep fixture, software, live observation and signal claims distinct.

Every live write, stream open, playback, capture, gain increase, interruption, system or firmware change, kernel boot or install requires separate explicit approval. Historical approvals are spent. No new dependencies, publication, pushes or further Aegis rules without authorization. No credentials, private logs or recordings in deliverables.
