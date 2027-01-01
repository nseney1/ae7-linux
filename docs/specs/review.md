# AE-7 implementation review

**Decision — revise the sequence and preserve the scope.** A successful switch and an audible identification tone establish a useful starting point. The next milestone is a repeatable, level-aware headphone reference that a user can safely preview, cancel and compare. Put the shared control model, consent checks and bounded transfer work ahead of advanced profiles and graphical controls.

Read the [revised plan](implementation_plan.md), [requirements](requirements.md), [design](design.md), [tasks](tasks.md) and [fresh-session prompt](handoff.md). The [final completeness review](completeness.md) maps each original phase to its remaining acceptance work. The [listening research](../headphone-quality.md) contains technical sources, timestamps and the assumptions for the DT 1990 Pro.

## Review record

Four independent reviews used the same [P0 input](plan-for-review.md), SHA-256 `9ed1a0231437d3f2cb646d8eec9426741e5c58fd8d59634a545ed8115af4280d`. The working tree was based on `e3b6c7a29b71a1d8aaf2be5e5738637c11e56a3d`. That commit alone contains no implementation. Review date was 2026-12-31 UTC. Evidence below refers to the working files, including untracked files.

- **Maintainability, correctness and performance** each had a separate read-only reviewer. The performance review used source and saved traces. The session owner ran the independent fixture measurements below.
- **Defensive security** used Codex CLI 0.180.0 with `codex exec --ephemeral --no-read-memories --sandbox read-only --model gpt-6-sol -c daybreak=true --effort high` and a plan-specific request. The CLI reported `gpt-6-sol`, high effort and read-only mode, checked the plan hash and returned six findings successfully. [Daybreak was requested for this invocation](https://help.openai.com/en/articles/20001607-using-daybreak-in-codex-cli). The CLI output did not independently attest server-side program activation. No persistent configuration was changed. The scope was consent, device ownership, privacy and release boundaries.
- **Reconciliation** checked the references against source, per-command fixture behavior, previous traces and [hardware evidence](../compatibility.md). Priorities describe possible impact if left out of the plan. High confidence means at least two independent inputs support the planning decision. Medium confidence identifies a single review judgment or a proposed design choice. Neither label proves a hardware effect. The tasks carry the tests for each decision.

## Conclusions that change the work

1. **Review the exact action.** The current code protects changes during an invocation. A second invocation constructs a new plan. Carry the reviewed operation through the CLI, later panel and recovery logic. Cancellation, device replacement or changed settings invalidate it.
2. **Keep level, format and signal evidence separate.** Master and Front both read 99, corresponding to 0 dB and +9 dB respectively. The same machine reported 32 significant bits on S32_LE and a 24-bit capability on the active HDA node. Both cases require preserving multiple observations. Neither clipping nor 32-bit output has been demonstrated.
3. **Prioritize the transfer loop over the GUI.** A fixed sleep exceeds some requested periods. The present two-way idle check follows aggregate progress. Fix both before drawing performance conclusions about the card.
4. **Measure before choosing defaults.** Test direct headphones against both module sockets, then processing and buffer choices. Leave the lowest suitable gain in place. Avoid prescribing a specific EQ curve until pad type, band behavior and listener preference are known.
5. **Ship components independently.** The core stays unprivileged and ALSA-only. The panel, optional integrations, driver patches and any separately approved encoder each need their own evidence.

## Findings and dispositions

All 25 findings are retained below. Fifteen were rated high impact. Multiple findings can share one implementation task. “Adopt” means included in the revised scope. “Investigate” requires measurement before a behavior change. “Defer” preserves a later milestone.

### Maintainability

| ID | Impact / confidence | Evidence and consequence | Decision and verification |
| --- | --- | --- | --- |
| M1 | High / High | `src/main.blood:32–67` dispatches string arguments. `src/route.blood:111–141,322–375` uses rendered values in decisions. UI wording could affect guard selection. | Adopt T03, T17. Both clients consume typed snapshots and outcomes. Compare plans, warnings and write traces across clients. |
| M2 | High / High | `src/route.blood:60–65,99–109` fills all channels and deduplicates guards by name. `src/profile.blood:26–41` adds independent guards. Composite plans can collide. | Adopt T03, T05. Merge by full key and channel, reject disagreements and prove each key locks once while untouched channels survive. |
| M3 | High / High | `src/pcm.blood:31–48`, `src/audio.blood:6–17,51–106` and `tests/pcm.c:208–270` assume i16 and 48 kHz. | Adopt T07–T09. One stream description drives both directions, timing and packing. Test exact bytes and partial progress. |
| M4 | Medium / High | `kernel/check_input.py:8–16` and `kernel/check_wedge.py:13–22` match complete text rows from `src/mixer.blood:216–235`. Appended annotations could break both. | Adopt T01, T02. Preserve current rows, add level details separately and pipe real fixture status into each checker. |
| M5 | Medium / High | `src/profile.blood:3–11,26–30` and `tests/route.py:183–198` enforce a strict ten-band format. | Adopt T06, T12. Keep v1 intact, version listening data independently and prove metadata never authorizes a write. |
| M6 | Medium / High | `Makefile:5–11`, `tests/reproducible.py:10–19` and `packaging/test_package.py:13–15,49–75` cover one binary with a fixed development version. | Adopt T18–T20. Derive the version from the changelog. Check contents, dependencies and reproduction per artifact. |

### Correctness

| ID | Impact / confidence | Evidence and consequence | Decision and verification |
| --- | --- | --- | --- |
| C1 | High / High | `src/main.blood:47–60`, `src/profile.blood:88–93` and `src/audio.blood:169–178` rebuild state and infer Low from index zero. General audio tests do not inventory the mixer. | Adopt T02–T04, T11. Bind settings, source, peak and profile contents. Reordered gain, missing scale, stale file or card must fail before stream or write. |
| C2 | High / High | `src/route.blood:149–156,252–276,340–363` guards unchanged entries and continues reverse rollback after failures. In a combined plan, dependent restoration might reactivate an unsafe path. | Adopt T03, T05. Include capture guards and dependency-aware recovery. A failed gain restoration must prevent dependent unmute. Preserve newer choices. |
| C3 | High / High | `src/status.blood:58–75` uses the control handle. `src/pcm.blood:128–161,199–213` negotiates only on apply. P1 blurred this distinction. | Adopt T02, T07. Keep negotiated details in explicit probes. Verify traces for status, preview, configure and transfer separately. |
| C4 | High / High | `src/audio.blood:53–106` widens i16 only to i32. Changing a format label alone would leave signed extrema, byte stride, pitch and timeout wrong. | Adopt T08. Test aligned signed 24-bit sources, full i32 extrema, peak limits, partial I/O and regression vectors for S16. |
| C5 | High / High | `src/audio.blood:63–106` starts capture separately and reduces it to peaks. Equal frame counts cannot determine delay or dropouts. | Adopt T10, T13–T15. Calibrate and correlate a marker and tail. Reject missing or ambiguous peaks. Distinguish physical paths and receiver decodes. |
| C6 | Medium / High | [Filter research](../headphone-quality.md#implementation-order-and-acceptance) and [kernel observations](../kernel.md) distinguish initialization, cache and output response. | Investigate T12, T16. Compare stock and patched results before mixer restoration and after resume. Measure effective response before claiming restoration. |
| C7 | Medium / High | [Existing panel prerequisite](../design.md#4-add-controls-then-a-desktop-panel), synchronous CLI and single-package tests leave cancellation and independent panel verification unspecified. | Adopt T17–T20. Exercise stale, canceled and partial outcomes with the shared core. Qualify CLI-only operation independently. |

### Defensive security and privacy

| ID | Impact / confidence | Evidence and consequence | Decision and verification |
| --- | --- | --- | --- |
| S1 | High / High | P0 lines 16–17, 20, 27 and [live operations](../testing.md#live-operations) require approval without binding the approval to preview data. | Adopt T04. Confirm one exact operation. A stale or canceled review acts on no live device. A cancellation during transfer enters controlled cleanup. |
| S2 | High / High | P0 lines 15 and 20 expand device selection. `src/alsa.blood:57–84` and `src/pcm.blood:164–181` already recheck hardware. | Adopt T03–T05, T07. Preserve strict rechecks in every client including rollback. Simulate replacement, ambiguity and renumbering. |
| S3 | High / High | P0 lines 17–18, 27 cover deliverables but leave local evidence retention open. `src/audio.blood:86–106` currently keeps peaks. | Adopt T10, T13. Bound in-memory analysis and inspect reports and error paths. A user-requested recording has a separate destination and consent. |
| S4 | Medium / Medium | `src/profile.blood:44–75` already uses create-new and checks loaded file identity. Private save permissions and migration policy are unspecified. | Adopt T06. Test owner and private permissions under differing umasks. Preserve symlinks, occupied paths and foreign files. |
| S5 | Medium / High | [Build instructions](../../README.md#build-and-inspect) assume an ordinary user. P0 has no equivalent panel or release check. | Adopt T17, T18. Verify normal-user operation and permission denial without elevation, privileged helpers or permission changes. |
| S6 | Medium / High | P0 line 21 names optional integrations. [CLI archive](../../packaging/README.md) currently installs no services or configuration. | Defer T19 until independently packaged. Confirm opt-in, narrow card matching, removal and preservation of other devices. |

### Performance and optimization

| ID | Impact / confidence | Current cost or risk | Decision and verification |
| --- | --- | --- | --- |
| F1 | High / High | `src/audio.blood:69–102` sleeps 1 ms on idle. This spans 1.5 periods at 48 kHz and 3 at 96 kHz with 32-frame periods. A 64-frame buffer at 96 kHz would last 0.667 ms if accepted. | Adopt T09. Use bounded descriptor readiness with both directions and cancellation. Test EAGAIN, simultaneous readiness, drain, hangup and XRUN. Target zero unconditional sleeps. |
| F2 | High / High | `src/audio.blood:63–76,101` resets one progress timer on either direction. A peer progressing for one second could mask a stall until about 1,250 ms. | Adopt T09. Track capture, playback and drain independently. Validate deadlines using a controlled clock without wall-time assertions. |
| F3 | High / High | Reusing `src/audio.blood:6–15,54,73` at 96 kHz would turn a 500 Hz tone into 1,000 Hz and halve a slot. Scaling frames alone yields a 7 s ceiling for a 3 s pattern. | Adopt T08. Derive all timing from the negotiated rate and test frequencies, fades, duration and deadlines. |
| F4 | High / High | The three saved duplex traces each show two configurations and no starts. A 512 → 128 frame change saves 8 ms of buffer capacity at 48 kHz. The driver conditionally estimates another 30 ms for effects. | Investigate T10–T13. Compare effects first. Report distributions, test duration, XRUNs and workload. Actual savings remain unknown. |
| F5 | Medium / Medium | `src/audio.blood:6–17,54–56,175–180` allocates the entire signal and generates it after switching headphones. Six channels require 1,728,000 payload bytes today. Scaling to S32 at 96 kHz projects 6,912,000. | Adopt T08. Prepare before switching. Two mono half-second templates and a 512-frame six-channel block would use 396,288 bytes, about 17.4× less payload. Confirm byte equality and actual memory use. |
| F6 | Medium / Medium | An earlier saved status trace counted 121 successful metadata and 71 value queries. A later [isolation check](../testing.md#automated-and-isolation-checks) counted 74 value reads. Repeating full discovery per UI event scales poorly. | Adopt T17. Coalesce events by complete key. Target one value refresh for a stable burst, full refresh on invalidation, and fresh checks before every change. |

## Measurements and limits

**Baseline executable SHA-256** `da62ed0008227a875ef2d93bd3c27a2d90441a85723268a0349ce7f13f976b79`. The suite returned 71 native and fixture checks plus two packaging tests. Blood lint returned zero findings. Two independent builds matched the baseline. Separately, actual fixture CLI status piped to the Input Source and Wedge Angle checkers returned 0 and 1 respectively. Both returned 2 with missing rows. A simulated Front change after opening the writable handle prevented every planned write. That covers the in-process check. The cross-invocation guarantee in C1 remains open.

**Fixture performance on this host.** Three warm-ups, then 30 fresh subprocesses per case with output captured. The Linux sound and PCM fixtures replaced the external boundaries. The sandbox had no `/dev/snd`. Times include process startup, fixtures and their assertions. No sample clock was running. These are offline costs, unsuitable for predicting sound latency or setting CI speed thresholds.

| CLI workload | Median elapsed ms | p95 elapsed ms | Median child CPU ms |
| --- | ---: | ---: | ---: |
| status | 1.066 | 1.189 | 0.951 |
| route headphones preview | 1.058 | 1.251 | 0.931 |
| simulated stereo test | 14.336 | 17.374 | 12.005 |
| simulated six-channel test | 95.721 | 178.058 | 93.453 |
| simulated duplex test | 16.411 | 27.873 | 14.131 |

Reproduce with the [fixture harness](../../tests/cli.py) and [PCM boundary](../../tests/pcm.c) built by `make test`. Create a temporary fixture with one card, use the CLI fixture's private environment and loader checks, and clear both logs before each run. Time only the subprocess via Python `perf_counter_ns` and child user plus system CPU deltas from `getrusage`. Use nearest rank p95 and median for p50. Compare identical builds, host load and fixture versions. Profile generation, interleaving and fixture verification separately before attributing the six-channel cost. No throughput improvement has been measured.

**Evidence limits.** The panel, approved recording/export flow, S32 transfers and revised recovery are proposals. No headphone playback, mic capture, installation, kernel loading or service changes were performed for these reviews. The hardware observations and listener result predate this review. The current plan can proceed offline regardless of equipment availability.
