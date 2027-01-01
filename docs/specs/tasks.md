# Implementation tasks and acceptance gates

Follow the [revised plan](implementation_plan.md), [requirements](requirements.md) and [design](design.md). Each task has one primary requirement. Review IDs refer to the [four-review report](review.md). Use the [progress record](progress.md) for implementation status, tests and outstanding hardware gates. The original work register below defines acceptance criteria. The [existing matrix](../compatibility.md) remains valid within its recorded limits.

## Execution order

1. Deliver T01 and T02 together. Capture passing legacy behavior before writing the failing test for the new option.
2. Implement T03, then T04 and T05. Start T06 and the offline part of T07 as their prerequisites allow. Complete T08–T10 before relying on wider transfers or measuring latency.
3. Prioritize T11. Prepare T12–T15 independently on fixtures. Run physical comparisons one at a time with approval. T16 can proceed as soon as a specific stock defect is documented. Do not condition a default release on an uninstalled kernel.
4. Keep T18 CLI checks active throughout. T17 requires a passing CLI matrix for the agreed scope. T19 is optional. T20 reports each component's qualification independently. An unanswered equipment question leaves that row pending.

## Work register

“After” lists implementation dependencies. Hardware evidence has separate gates below. “Start” means no new code prerequisite.

| Task | Requirement | Design | After | Findings | Deliverable |
| --- | --- | --- | --- | --- | --- |
| T01 | R01 | D01 | Start | M4 | Protect discovery and the two kernel checker inputs |
| T02 | R02 | D01 | T01 | M4 C1 C3 | Add optional dB rows and verify two isolated invocations |
| T03 | R03 | D02 | T02 | M1 M2 C1 C2 S2 | Typed plans with complete control keys and channel masks |
| T04 | R04 | D02 D03 | T03 | C1 S1 S2 | Review one immutable operation and invalidate stale requests |
| T05 | R05 | D03 | T04 | M2 C2 S2 | Dependency-aware recovery with per-key results |
| T06 | R06 | D04 | T05 | M5 S4 | Private EQ v1 storage and versioned listening profiles |
| T07 | R07 | D05 | T03 | M3 C3 S2 | Exact PCM metadata and layout validation |
| T08 | R08 | D05 | T07 | M3 C4 F3 F5 | S16 and S32 transfers, rate-derived signal and bounded buffers |
| T09 | R09 | D06 | T05 T08 | M3 F1 F2 | Readiness, cancellation, per-direction progress and drain |
| T10 | R10 | D04 D06 D07 | T09 | C5 S3 F4 | Bounded measurement and calibrated delay |
| T11 | R11 | D07 | T10 | C1 F4 | Direct and SB1521 headphone reference |
| T12 | R12 | D07 | T06 T11 | M5 C6 F4 | Reversible effect comparisons and purpose-specific profiles |
| T13 | R13 | D04 D07 | T10 | C5 S3 F4 | Mic, line, monitor and duplex qualification |
| T14 | R14 | D07 | T10 | C5 | Discrete speaker routing and bass calibration |
| T15 | R15 | D07 | T10 | C5 | Distinct optical receiver modes |
| T16 | R16 | D08 | T01 | C6 | Per-defect CA0132 regression and patch evidence |
| T17 | R17 | D09 | T05 T06 T09 | M1 C7 S5 F6 | Shared-core native panel after CLI hardware acceptance |
| T18 | R18 | D09 | Start | M6 C7 S5 | Reproducible artifacts and independent package lifecycles |
| T19 | R19 | D09 | T18 | M6 C7 S6 | Separately enabled UCM2 and desktop comparison |
| T20 | R20 | D09 | T18 | M6 C7 | Platform and release matrix for each delivered component |

## First delivery in detail

### T01 — Protect current consumers

- [x] Read [the fixture](../../tests/cli.py), [sound boundary](../../tests/sound.c), [kernel evidence](../kernel.md) and both checker entry points. Run baseline commands from [the handoff](handoff.md). Capture current outputs before changing behavior.
- [x] Feed the actual fixture executable's stdout through both checker processes with a bounded timeout. Assert process success before checking stdout. Default fixture Input Source returns 0, Wedge Angle returns 1 with `Wedge Angle 10 outside 20..180`. Missing or duplicate rows must return 2. The live stock input list differs from the fixture. Never require a passing stock driver as an offline precondition.
- [x] Preserve these assertions for plain status and the levels mode. The baseline checks should already pass. The new invocation is the first expected failure. Do not change checker regexes to accommodate extra output on existing rows.

### T02 — Read-only levels

- [x] **Red.** Add a public `status --levels` case to `tests/cli.py`. Expect command success, the existing raw rows and separate level details. Confirm the existing CLI rejects the option. Introduce an independent TLV scenario in `tests/sound.c` without changing the default values. Exercise Master 99 → 0.00 dB, Front 99 → +9.00 dB, Front 90 → 0.00 dB, unequal channels, attenuation, a mute sentinel, missing scale, invalid raw value and a real I/O error. Use libasound's conversion code against the simulated device.
- [x] **Green.** Parse and document the option in `src/main.blood`. Extend control FFI and the status renderer following D01. Reject duplicate flags and invalid watch bounds. Preserve the normal watch and its one-event semantics. Test missing, busy, inaccessible and replaced hardware. An unavailable scale leaves the raw reading visible. A disconnected device fails with a diagnostic.
- [x] **Isolation.** Add failing trace cases first in `tests/trace_tests.py`, then narrow support in `tests/isolation.py`. Run both `status --watch 100` and `status --levels --watch 100`. Include a positive TLV read, a TLV write attempt, wrong fd, failed forbidden call and an altered command. Keep socket isolation and dependency inspection. No broad ioctl allowance.
- [x] **Exit.** Run `make test`, `make lint`, `./build/ae7 --help` and `make isolation` with verified read-only host access. Independently compare the level conversions. Record exact counts, trace results and pending host evidence if inaccessible. Update current usage, test guide and matrix without claiming signal quality. Report the Aegis outcome.

## Control and data tasks

| Task | First public behavior to test | Implementation and exit |
| --- | --- | --- |
| T03 | Combine a route, EQ and single-channel change. Verify an untouched channel survives, a conflicting target is rejected and similar names with distinct keys cannot collide. | Separate parsing and rendering in `src/main.blood` from decisions in `src/route.blood` and `src/profile.blood`. Keep one planner. Prove guard coverage for output, capture, return and automatic selection. Test locks and write order in `tests/route.py`. |
| T04 | Change only a gain label, route, selected input, file contents or level between review and confirmation. Reject without PCM opens or writes. Cancel and simulate EOF. | Carry a single-use reviewed operation through execution. Test stale preflight separately from a conflict detected after opening. Document the proposed change to `--apply`. Preserve preview behavior and independently confirm gain and boost increases. Test automation only after defining single-invocation authority. |
| T05 | Fail a gain restoration after a later step failed. Verify dependent unmute never executes and independent safe changes are restored. | Journal attempted writes, including cache changes on error. Test late failures, lock contention, external drift, device replacement, cancellation during transfer and cleanup errors. Inject source and level drift after negotiation on stream-only tests. Require zero samples in that case. Verify original plus recovery diagnostics and closure of all handles. |
| T06 | Save under a permissive umask and reject any group or world access. Repeat with occupied, symlink, changed, malformed, duplicate and oversized inputs. | Keep existing EQ round trips. Add create-new semantics for additional profile types and explicit migration. Inspect permissions and owner. Verify unknown fields, listening notes and imports cannot cause writes. |

## PCM and optimization tasks

| Task | First public behavior to test | Implementation and exit |
| --- | --- | --- |
| T07 | Return inconsistent format width, physical width, subformat and reported bits in `tests/pcm.c`. Check each field and unknown effective precision independently in `tests/pcm.py`. | Extend `src/pcm.blood`. Test each device, rate and direction, mismatch, busy, partial duplex setup and close errors. No live probes until T04–T05 and separate approval. Trace no start, transfer, mixer write or connection for applied probes. |
| T08 | Check bounded input with partial frames and changed content. Test the D05 signed vectors and full i32 minimum, exact S16 regression bytes, silent slots, fade endpoints and noninteger cycle lengths. Force repeated short writes across channel boundaries. | Split packing, generation, metering and transport in `src/audio.blood`. Verify exact source playback, 44.1/48/88.2/96 kHz timing, bounded allocation, retained tails and computed peaks. Measure generation cost, total memory and transfer cost separately against the baseline. |
| T09 | Hold playback at EAGAIN with capture progressing, then reverse. The stalled peer must time out on its own clock. Repeat with drain stalled. | Replace idle sleep. Inject readiness, cancellation and monotonic time at the OS and ALSA boundaries. Exercise both ready, interrupted waits, zero progress, hangup, XRUN, suspend, drain and close failure. Check no busy loop, leaked handle, replay or missed rollback. |
| T10 | Inject a known delayed marker, then noise only, two peaks, a clipped signal, clock drift and a missing tail. Reject unreliable delay estimates. | Validate bounded memory and summary-only output under success, cancellation and error. Establish repeatable calibration and report raw and adjusted delay, spread, workload, duration and XRUN count. Verify DSP state before varying buffer sizes. |

For T08–T10 repeat the [fixture benchmark](review.md#measurements-and-limits) on the same host and identify how much work occurs inside the fixture. Compare before and after using the same compiler, data and workload. No assertions on real elapsed time. A claimed improvement needs both a measured delta and unchanged behavior. When approved, compare 128/512, 64/256 and 32/128 frames at 48 kHz in that order under the same load. Record negotiated sizes separately from sustained simultaneous I/O and physical latency. Predeclare repetitions and duration. Require zero XRUNs and no missing frames on every run before recommending a size. If no smaller option qualifies, retain the clean baseline or report no qualified setting.

## Hardware and driver tasks

| Task | Offline gate | Authorized validation and evidence |
| --- | --- | --- |
| T11 | Reject a reference when gain labels, dB scale, profile, source, active or return levels differ from review. Verify preparation precedes activation. | Confirm model and pads, compare direct, inner 3.5 mm and 6.3 mm individually. Follow [the load and listening procedure](../headphone-quality.md). Record automatic versus manual behavior, channel identity, balance, noise, distortion, level matching, inactive path and restoration. |
| T12 | Reproduce stale preset, filter-cache mismatch and contradictory spatial settings on fixtures. Never infer bypass. | Implement typed controls for verified features. Measure each band and effect independently, including return to reference. Inventory remaining CA0132 controls and record an implementation, a specific blocker or a demonstrated limit per feature. Compare music, gaming, film and monitoring. Keep Scout Mode, proprietary processing, Direct Mode, native DSD and higher-rate evidence distinct. Pass a direct stock inconsistency to T16. |
| T13 | Reject unreviewed capture, wrong source, unbounded recording or occupied destination. Ensure meter-only runs never save samples. Save known stereo frames with short reads, verify exact bytes, sample layout, duration, ownership and permissions. Test disk-full and close errors, cancellation and incomplete outputs. | Compare card mic and line, module built-in, 3.5 mm, 6.3 mm and headset input where applicable. Check priority, silence, clipping, mute, boost and processing. Prove What U Hear separately, then simultaneous duplex. Hardware monitoring and file recording need distinct approvals. |
| T14 | Simulate channel permutations, unexpected layouts, partial blocks and conflicting mute or crossover changes. | Use known cabling and isolated slots. Confirm each speaker, stereo, LFE, full-range switches, bass crossover, crosstalk and restoration. Test distance and delay only when a control path is established. |
| T15 | Implement the explicit encoded transport in D07. Check complete and split bursts against independent vectors. Reject malformed data, unconfirmed receiver, wrong mode or unsupported stream. Verify conditional restoration of IEC958 state. | Confirm stereo first. Implement separately available encoding and mirroring paths after approval. Validate passthrough, live encoding and mirrored output with the appropriate receiver. Record exact decoder, format and channels. Distinguish optional software encoding from hardware support. |
| T16 | Preserve per-defect public reproducers and positive, negative and malformed cases. Review [current candidates](../kernel.md). | Refresh matching source and upstream comparison. Verify each candidate separately and together, compile and link in a separate tree. With approval test stock versus patched boot before mixer restore, resume and other affected models. No sign-off or submission on behalf of the owner. |

## Panel and distribution tasks

| Task | First test or blocking evidence | Implementation and exit |
| --- | --- | --- |
| T17 | Require a passing agreed CLI matrix and approved toolkit. Run the same request headlessly through each client, including cancellation and device loss. | Build the native adapter and all views in D09. A burst of stable events on one key should need one value refresh per cycle. Validate keyboard navigation, focus, contrast, scaling, narrow windows and stale previews. Compare worker wakeups, idle CPU and latency during events. |
| T18 | Compare archive manifest and dependencies against a CLI-only installation without desktop packages. Verify version changes propagate to every artifact. | Extend `packaging/`, `Makefile` and `tests/reproducible.py`. Compare clean builds and extracted files per component. On approved test systems verify ordinary-user operation, denial, install, upgrade and removal without kernel, firmware or user-file changes. |
| T19 | Simulate a second HDA device, absent desktop and disconnected optional adapter. Verify narrow matching and no implicit default change. | Review existing UCM2 support before adding any configuration. Exercise absent, disabled, enabled and removed states on authorized systems. Compare native operation and other devices each time. |
| T20 | Identify missing evidence cells before each release. A passing fixture or another distribution cannot fill a cell. | Separate Mint 22.3 and Ubuntu 24.04 LTS, ALSA-only and desktop, multiple cards, cold boot and suspend/resume. Record faults, known limitations and exclusions. Qualify each released artifact independently. Obtain permission before publishing. |

## Definition of done

For each code change capture a meaningful failing case, the passing behavior, affected tests, full local suite, lint, executable verification and applicable isolation or packaging checks. For each live-capable command trace the preview separately from any authorized application. Check zero writes and zero PCM opens for previews, only reviewed operations during apply, no starts or sample transfers in probes, expected direction and frame counts for transfers, no subprocesses, sockets or unrelated devices, and a before/after readback. Use the [existing test guide](../testing.md) for operator procedures. Preserve failed results and unrun checks with reasons. Report Aegis outcomes for the actual edited paths. Record remaining approvals separately. Never use a test result, a saved plan or a completed task as permission for a live action.
