# Audio quality implementation plan

**Decision for the next session, 2027-01-01 UTC.** Begin Q01 and Q02 with an offline stereo analyzer. Preserve every native control, review, status row, transfer and package contract. Use the [task register](tasks.md) as the execution order. Neither this proposal nor the availability of a control grants permission to use a device.

## Ground truth and goals

The [native checkpoint](../progress.md) has exact integer paths, finite raw stereo file support, guard and recovery checks, a loopback estimator and two independent Debian components. The [matrix](../../compatibility.md) still has real hardware gaps. The quality effort must be usable on a machine without this card or a desktop session. No new dependencies, real-time scheduling changes, data downloads or hardware writes are needed for the initial work.

1. Give the user a precise answer about the supplied digital signal. Make uncertainty, unavailable results and costs visible.
2. Establish bit-exact bypass and an independently checked measurement path before changing samples.
3. Compare explicit processing choices at matched level and with a declared latency budget. Keep a dry reference and a credible way back.
4. Admit an algorithm to a live route only after its offline accuracy, authorization, resource, recovery and physical gates have passed for that scope.

## Priorities

Impact is the consequence of a wrong result or the usefulness of a verified one. Effort is a relative planning estimate. Small work affects one existing boundary. Medium work adds a reusable algorithm or evidence schema. Large work crosses execution, validation or device boundaries. Confidence concerns the stated problem, never successful implementation. High uses independent checks or sources. Medium uses one authoritative method, a reported result or an unmeasured design.

| Tier and finding | Impact / effort / confidence | Evidence and proposed fix | First paths and exit check |
| --- | --- | --- | --- |
| 1. Discovery blocks device-free analysis | High / small / high | [Current dispatch](../../../src/main.blood) discovers hardware after recognized commands. The existing [file reader](../../../src/samples.blood) can validate a snapshot separately. Dispatch a dedicated offline request first. | Q01, `src/main.blood` and proposed `tests/analysis.py`. Real process succeeds without devices, graph, sockets or sound configuration. |
| 1. A long full-scale S32 input overflows a single energy counter | High / medium / high | [Exact bounds](algorithms.md#integer-reference) and independent arbitrary-precision checks. Keep integer samples until a requested transform. | Q02, `src/samples.blood` and proposed `src/analysis.blood`. All partitions and extrema agree with the independent oracle. |
| 1. Meters can confuse peaks, programme level and exposure | High / large / high | [Metering evidence](research.md#metering) and the existing [level guide](../../audio/dynamics.md). Separate measurement branches and refuse an unsupported result. | Q03–Q05. Check rate-specific vectors, final tails, channel maps, units and unavailable states. |
| 1. A processed preview might authorize a different signal | High / large / high | [Native consent](../../../src/review.blood), [transaction recovery](../../../src/transaction.blood) and [safety review](review.md). Bind input, processor order, render, settings, destination and return state. | Q06. Stale or cancelled requests cannot reach an unreviewed operation. |
| 2. Conversion, filtering and dynamics can add delay or overload | High / large / high | [Signal and dynamics evidence](research.md#dynamics-and-normalization). Start with an independent scalar reference, static coefficients and a measured post-chain peak. | Q07–Q10, proposed `src/resample.blood`, `src/filter.blood`, `src/dynamics.blood` and `src/quantize.blood`. Impulse, sweep, alias, envelope, quantization and bypass tests. |
| 2. Pad and placement variation can dominate a preference | High / large / high | [Listening path](research.md#the-actual-listening-path) and [owner equipment](../../headphone-quality.md). Validate unseen seatings and positions before proposing correction. | Q11–Q12. Simulated records first. Actual correction waits for calibration, repetition and separate permission. |
| 2. Performance and CPU can move in opposite directions | High / medium / high | [Measured comparison](../../performance.md#when-workers-help) and [scheduling research](research.md#scheduling-and-data-structures). Compare data layout, vectorization, scratch reuse and bounded scheduling. | Q15 throughout implementation. Keep one device owner. Reject a candidate that trades quality or total CPU for a shorter batch without a separate decision. |
| 3. Decoding and restoration can obscure provenance | High / large / medium | [Coding](research.md#coding-and-reconstruction) and [restoration](research.md#voice-and-restoration). Separate lossless, perceptual, spatial, generative and capture experiments. | Q13–Q14. Exact decoded references or matched listening plus model and asset review. No automatic enhancement. |
| 3. Deployment can outpace evidence | High / large / high | [Release ledger](../qualification.json) and [component procedures](../../../packaging/README.md). Qualify immutable component builds and retain failures and unrun gates. | Q16–Q17. Existing native and new quality matrices both pass for every claimed route before a release. |

## Sequence and stop conditions

* **A. Offline facts.** Read the [requirements](requirements.md) and [design](design.md). Build Q01–Q02 together. Demonstrate the intended initial failure with a valid file, then the positive and negative cases. Q03, the 48 kHz portion of Q04 and Q05 may then advance independently.
* **B. Rendering.** Q06 introduces an immutable offline plan and exact bypass. Q07 supplies conversion tests needed for high-rate Q04. Q08–Q10 build independent reference stages and a single explicit output boundary. Complete Q10 before accepting Q09’s final integer ceiling. Keep full-tail convolution tests separate from shorter, explicitly aligned render policies. Unqualified stages remain disabled in user-facing builds.
* **C. Experiments.** Q11–Q14 have independent offline work. A missing microphone, analyzer, speaker set, decoder, permission or asset license blocks only the affected experiment. Do not infer a vendor equivalent. Keep Q15 running against each meaningful performance change.
* **D. Deployment.** Q16 requires an accepted offline path for the exact chain, an authorized test protocol and the applicable native gates. Q17 records component and release evidence. The T17 panel, UCM policy, kernel candidates and production encoded output retain their prior gates.

Before each increment, use the [review dispositions](review.md), define the observable failure, freeze fixture inputs and record what would disprove the proposal. For each change capture the failing behavior, successful case, independent reference, failures, measurements and residual uncertainty. Re-run the [offline suite](../progress.md#inputs-and-offline-verification). Correct a regression at its source before continuing dependent work.

## Decisions still open

* Which playback and capture routes will the first quality release advertise, and which platforms actually have access to them?
* What independent measurement equipment, calibrated load, coupler or microphone is available? The current owner reports only the headphones. Keep physical recommendations pending.
* Is a separately approved library or dataset justified for conversion, compression, binaural rendering or objective metrics? The default remains the existing toolchain with no additional imports or downloads.
* Which target, allowed gain, listening protocol and latency ceiling does a particular use case need? No universal correction, loudness target, boost or smaller device period follows from this specification.

The [handoff prompt](prompt.md) is ready for a new implementation session. This plan does not close remaining native hardware work.
