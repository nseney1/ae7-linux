# Audio quality implementation plan

**Checkpoint, 2027-01-01 UTC.** The [offline analyzer](evidence.md#offline-analysis) implements Q01 and Q02. Keep the later [experiments](tasks.md) separate from public commands until their acceptance criteria are met. Preserve every native control, review, status row, transfer and package contract. No device permission follows from this plan.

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
| 1. Discovery could block device-free analysis | High / small / high | [Current dispatch](../../../src/main.blood) separates analysis from hardware discovery. The existing [file reader](../../../src/samples.blood) can validate a snapshot separately. Keep offline dispatch first. | Q01, `src/main.blood` and `tests/analysis.py`. Real process succeeds without devices, graph, sockets or sound configuration. |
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

## Offline work after the measurements

The 2027-01-01 UTC trials at `b264509` establish four constraints on the next implementation. The [peak estimate](band-model.md) can miss the reference. Checking the [duplex loop](duplex.md) more often costs CPU and cannot recall queued sound. The [reader comparison](native-cost.md) leaves a 24-bit regression. A [codec label](codec.md) can hide a precision change. Keep the serial reader, the existing transfer owner and byte-exact dry output. No candidate measured so far authorizes replacing them.

Work from the following dependencies. Each row starts with an observable failure in a disposable executable or standalone validator. Retain the first counterexample and independent comparison in the [run record](evidence.md). Keep the current v1 summary stable.

| Order | Scope | Exit check for the offline work |
| --- | --- | --- |
| 1 | Q07 then Q04, Q05 independently | Verify the three integer widths at all four rates, including a single low bit, both signs and incomplete source hops. Compare spectral band integrals across hopped windows against a direct transform and time-domain energy. |
| 2 | Q06 and dry Q10 | Bind the typed plan, reviewed bytes and source to one private synthetic destination. Fail on replacement, cancellation, stale confirmation and partial delivery. Preserve exact original bytes through the last short block. |
| 3 | Q08, Q10 then Q09 | Exercise one fixed stage order in memory. Check the complete and aligned impulse tails, deterministic reset, independent quantized words, seeded reduction and the final peak on those words. Withhold processed export whenever the protective allowance is unknown. Compare linked lookahead approaches against a serial oracle. |
| 4 | Q11, Q12 and Q14 | Test held-out positions, competing low-frequency paths and difficult reference timing with generated controls. Keep listener, device, calibrated and speech assessments separate. Carry forward the scoped Q13 results without adding a decoder. |
| 5 | Q15, Q16 and Q17 | Retain paired observations and negative controls. Check authority and cleanup with simulated boundaries only. Bind offline evidence to an exact build, inputs and methods, validate failed history, repeat private isolation and independent package builds. Keep strict release failures visible. |

A passing fixture changes only its own evidence class. Opening a stream, a listening trial, installing a package, acquiring assets, adding a dependency or expanding the shipped command set each has its own unmet prerequisite. Integration into the development and main branches carries no release or device approval.

## Remaining independent work

**2027-01-01 UTC.** The first five steps above now have generated evidence. The complete comparison still lacks native installations and physical measurements. Continue in the order below. The extra trial interfaces live only in disposable tools. Preserve the first rejected estimates and the measured overhead even if a later method works.

1. **Q03 and Q15.** Extend the [ideal continuous reference](ideal.md) through ten seconds. Test a short known miss first, then require independent enclosures of both signs and every phase. Use a worst-case finite sequence at each rate, compare the returned point against a direct sum and measure the cost against identical validation. Treat the waveform model as a separate assumption.
2. **Q15.** In the reader, test whether the valid signed 24-bit range can rule out the two existing aligned carrier markers without a second pass over a valid chunk. Keep the exact marker refusal ahead of a different sign error anywhere in the same chunk. An error in an earlier chunk must remain first. Preserve every accepted byte, guard and recheck. Keep the [existing thresholds](native-cost.md#scalar-trial-conditions), including early failures. Reject a candidate on any failed comparison.
3. **Q05.** The direct transform on generated shapes has no signed file path. Exercise an explicitly selected channel and frequency interval on generated PCM at each accepted precision and rate. Require a bounded aggregate only. Test silence, partial bands, a changed low bit, padding and incomplete hops. Check against direct frequency sums and window-weighted time energy. Keep the direct reference. Measure any separate generic transform at several lengths before reuse.
4. **Q08.** Measure scalar full convolution first. Only investigate transformed convolution with a plausible work crossover. Check the entire returned sequence, both overlapping ends, non-integral block counts, state reset, delay and memory. Use original generated taps, with no room or headphone correction claim.
5. **Q14.** In a test separate from the [known-clock comparison](echo.md), withhold overlap labels from the candidate. Use held-out generated far and near sequences. Count mistaken updates, rejected training opportunities, residual energy and distortion separately. A heuristic cannot confer permission, replace the dry reference, repair a missing clock or qualify speech.
6. **Q16, linked only.** Measure [early expiry during source recheck](dry-review.md#expiry-while-rechecking-files). Preserve every file and stream guard. Count work after an injected expiry and measure the cost of any added checks. The duration of a blocked filesystem call remains unknown.
7. **Q15.** Separately [account for tracked heap activity](allocations.md). Reconcile sites, reject a substituted profiler target and measure both the analyzer and the observer against matched controls before considering reuse.
8. **Q15.** Compare [one retained buffer](reuse.md) to the original per-chunk allocations. Require the original short read, partial tail, error, cancellation and carrier behavior. Reconcile the allocation site before timing. Keep the predeclared target and regression limits.
9. **Q07 and Q15.** Add a [conditional whole-band estimate](response.md) for the actual converter taps. Exercise a narrow negative control first. Measure setup and phase costs separately from the added grid and keep all existing time-domain tests.
10. **Q15–Q17.** [Repeat the linked receiver builds](fixture-builds.md) under two independent roots. Retain debug data and all earlier differences. Require byte equality within each pair before repeating the duplex, binding, consent and expiry measurements.
11. **Q13 and Q15.** Compare [seeks and missing packets](seek.md) with uninterrupted output from each decoder. Retain S32 precision failures. Separate lost pages from declared empty frames, score errors inside and outside gaps and pair process costs at the same positions.
12. **Q01–Q02.** Recheck [isolated reads and output](analysis-grid.md#isolated-reads-and-output-failure) on the full grid including signal masks, late malformed data and redirected output. Test missing cancellation checks and output before close in trace replay.
13. **Q15 and Q16.** Test a [short return or interruption](retries.md) within one file chunk or plan. Require permission before every retry in a linked trial. Bound interruptions, retain cleanup errors and compare ordinary successful and failing transfers against the chunk guard. Repeat on independent, byte-matched fixture builds.
14. **Q08 and Q15.** Check the [quiet end of an impulse response](decay.md) through underflow. Verify every binary64 word, the next two samples, rounded residual energy and zero-state reset. Compare repeated checking with repeated filtering on the same generated input and interruption points.
15. **Q17.** Repeat the [package comparison](distribution.md) for the final verified revision, after independent builds and both fixture isolation checks where available. Verify the final branch trees. Preserve strict release denials, prior measurements and pending native work.

## Decisions still open

* Which playback and capture routes will the first quality release advertise, and which platforms actually have access to them?
* What independent measurement equipment, calibrated load, coupler or microphone is available? The current owner reports only the headphones. Keep physical recommendations pending.
* Is a separately approved library or dataset justified for conversion, compression, binaural rendering or objective metrics? The default remains the existing toolchain with no additional imports or downloads.
* Which target, allowed gain, listening protocol and latency ceiling does a particular use case need? No universal correction, loudness target, boost or smaller device period follows from this specification.

The [handoff prompt](prompt.md) is ready for a new implementation session. This plan does not close remaining native hardware work.
