# Evidence and review checks

[Audio guide](README.md) · [Engineering](engineering.md) · [Listening](listening.md)

## Reporting

A useful issue starts with the smallest observation that others can check. Give the exact command with private arguments replaced by descriptions, software versions, expected behavior, actual outcome and whether anything changed. Start with a read-only query or a reproduction on a fixture. Do not repeat a live action just to collect a report.

| Evidence | Example of a defensible statement | What remains open |
| --- | --- | --- |
| Fixture | Simulated short reads preserved the exact stereo bytes | Hardware timing and converter output |
| Metadata | A mixer scale mapped a raw value to a signed gain | Signal level at a connector |
| Negotiation | One device accepted a specific layout, format and buffer | Sustained data transfer |
| Transfer | A stream completed its requested frames | Physical channel identity and quality |
| Listening | One listener identified left then right on one socket | Other jacks, distortion and safe sound level |
| Measurement | A calibrated setup measured a response under stated conditions | Other loads, pads, firmware and builds |
| Qualification | A named build passed declared cases on a specified platform | Untested routes and platforms |

Example of a **synthetic fixture report** suitable for an issue

> The simulated card returned Wedge Angle 10 with a reported range of 20–180. I expected the checker to reject the outlier. It returned 1 for both plain and level-enabled status. No physical card was involved.

Record failures and their scope even if a later run passes. Use “pending” for a missing test, “blocked” with a specific reason and “rejected” with the operation and error. Reserve “unsupported” for a demonstrated limit on an identified path and version. A desktop port can disagree with native ALSA. Report both observations independently.

## Measurement record

When comparing a file analysis across builds, keep the input format, channels, length, executable, unshipped probe, method revisions and expected results together. Keep separately reviewed hashes of the original plan, reports and failed trials. The [checkout procedure](../testing.md) checks two development packages and generated signals. A matching digital result cannot establish a listening level, measured headphone response or an installed route.

For reproducibility keep a versioned record locally. Share only necessary, consented summaries.

* Identify the software revision, artifact and package hashes, compiler, OS, kernel, ALSA and optional service versions. Include the tested route and the exact feature claim.
* Describe the stimulus, permission to use it, sample rate, valid bits, channel map, expected peak and duration. Use a public test-vector ID or a synthetic procedure. Omit private content, paths and fingerprints of personal recordings.
* Record the physical connector, load, knob position, pads, wear, seating procedure, gain, active and return levels, filters and ordered processing stages. Separate driver readback from independent observations.
* Describe calibration date, measurement method, instrument floor, bandwidth, uncertainty, baseline, number of trials, spread, dropouts and excluded trials. Preserve raw and adjusted latency separately. Report restoration and any unresolved change.
* Keep client names, personal settings, graph dumps, voice samples, recordings, serial numbers and identifying logs private. A failure report needs the operation and reason. It rarely needs all terminal output.

## Review map

These identifiers connect the original engineering reviews to ongoing acceptance tests. The rows describe what a contributor must protect. They imply no new hardware qualification.

| Review | What to check | Test or evidence |
| --- | --- | --- |
| M1, M2 | CLI and future panel share typed decisions. Each control has a complete identity and channel mask. | Conflicting edits fail, compatible channels survive, each key locks once. |
| M3, C4, F3 | A validated stream description drives width, alignment, slots, rates and timing. | [Exact vectors](signal.md#formats), extrema, channel order, pitch, fades and short transfers. |
| M4, C3 | Existing status rows stay parseable. Levels, previews, probes and transfers have distinct authority. | Both kernel checkers consume fixture outputs. Trace each mode separately. |
| M5, S4 | EQ v1 and listening v2 remain separate. Import never grants consent. | Strict field checks, private create-new files, refusal of occupied or replaced destinations. |
| M6, C7, S5, S6 | Release components, permissions and optional desktop policy have independent gates. | Ordinary-user success and denial, version consistency, removal and unchanged unrelated devices. |
| C1, C2, S1, S2 | One review binds one operation and both routes. Identity and ownership must still match. | Cancel or change a guard. Expect zero early action, no samples on late preflight failure, and no dependent unmute after failed recovery. |
| C5, S3 | Metering, recording, source identity and physical delay require separate evidence. | Private summaries, bounded exports, ambiguous markers rejected, physical isolation and calibrated loopback. |
| C6 | Cached filter, preset, crossover or control labels can disagree with the signal. | Verify measured response before, during and after the change. Check stock boot and resume separately. |
| F1, F2 | Each stream and drain must progress independently while cancellation remains observable. | Scripted readiness, busy loops, interrupted waits, peer stalls, XRUN, loss and cleanup. |
| F4, F5 | DSP, buffering, allocation and physical delay have different costs. | Compare matched loads and exact samples. Measure process CPU and memory separately from round-trip delay. |
| F6 | A burst of unchanged metadata should trigger bounded UI work. | Coalesce by key. Rediscover after lost events, resume or topology change. Refresh before acting. |

## Additional reviews

The completeness pass added checks for exact file playback and private recording, drift on streams without mixer writes, explicit carrier framing, effect-by-effect evidence, repeated latency trials and panel prerequisites. Treat every unavailable piece of equipment as a named open test.

**Runtime safety.** Bind the entire ordered processing chain, destinations, duration, peak margin and recovery to one review. Reject silent gain, format or route changes. Recheck before the first sample and stop on invalidation. Keep encoded optical data out of PCM processing. One owner must finish cleanup even if a UI closes. Exercise errors with distinctive synthetic private markers and verify those markers never appear in reports.

**Release safety.** Declare scope before qualification. Include every advertised optional route. Check artifact hashes, platform, ABI, licenses, notices, measurement provenance and reruns. Compare package and kernel results independently. The original project uses MIT terms. Linux contributions follow the applicable kernel license. An archive that extracts correctly still needs an approved installation and lifecycle test.

**Algorithms and CPU.** Rebind full control identity for every label and verify lock ownership during execution. Keep temporary mutes in effect through dependent changes. Use bounded immutable source verification, exact integer arithmetic, measured marker pruning and portable block operations. Keep a serial baseline. [Timing results](engineering.md#workers) for a batch cannot by themselves justify concurrent device access.

**Aegis review.** Preserve raw driver evidence, level semantics, PCM precision, private profiles, explicit live consent and optional component boundaries. Recheck the channel map immediately before transfer. Verify temporary transitions and reverse dependencies, including Voice Focus and both crossover caches. Guard the mirror and receiver on optical paths. Preserve capture and graph privacy. Keep manuals, examples, the installed guide, research records and support claims synchronized. An advisory or a passing check cannot authorize a live action.

## Kernel boundaries

Two source candidates address separate stock observations. The Wedge Angle cache reports an out-of-range value. The AE-7 Input Source list advertises a Front Microphone choice that the driver’s setter does not accept on this model. The module shares the card input. A listed extra source cannot verify a separate physical microphone.

Preserve a direct ALSA reproduction and compare the matching distribution source with upstream. Check patch application, compilation, linking, an approved boot before mixer restoration, resume and other models separately. No application package installs a driver or firmware. The filter, EQ and crossover discrepancies still need independent signal evidence before drawing physical conclusions.
