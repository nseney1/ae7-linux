# Audio quality review record

**2027-01-01 UTC.** This review concerns proposed work against native source `89581660756d13b62d44e5203f0d14dcf5105534`. It does not qualify new behavior. Use [the task register](tasks.md) for failure cases and [the evidence protocol](measurement.md) for proof. Review acceptance, implementation success, physical qualification and publication remain separate.

## Implementation follow-up

The [run record](evidence.md) applies to the later working tree at `d7a0078`. Independent subprocess review reproduced a filename collision after invalid UTF-8 replacement and an uninterruptible full stdout pipe. The analyzer now checks original argument bytes before lookup and restores the signal mask before output. Both regressions have public tests. The same review found exact agreement for generated full-length inputs across all three formats. The native one-period cancellation requirement still fails in duplex simulation. No live line of evidence changed.

The [trace comparison](analysis-grid.md#isolated-reads-and-output-failure) accepted both premature output and missing cancellation reads in replay. The strengthened replay checks the order and extent of every chunk and records signal mask changes. The expanded namespace check includes the long and short cases and failures at the final sample. An independent partial sink check confirms the need to discard failed output even if it parses.

The [continuous reference](peak-budget.md) exposed a larger miss than the original finite grid, and the post-rounding comparison caught the test harness using a fixed 4× factor. Review checked the derivative, infinite tails, midpoint arithmetic, work limit and analytic controls. A polarity comment now covers both signs of the centered spectrum. The [one-period experiment](evidence.md#one-period-trial) reproduces the native failure and demonstrates a possible correction only in a linked test build. Keep the cost increase, original queue disclosure gap and unqualified routes in the decision.

The [full-length check](ideal.md#independent-full-length-maximum) adds a constructive maximum and exposes a 12.145832 dB discrepancy on one ten-second sequence. Check the actual binary weights and multiplier table, both slot scales and the complete output including extrema beyond the file. The finite result agrees with direct convolution of the chosen taps. The models disagree, so a small calculation error cannot select a protective allowance.

A finite frequency list can miss a stopband peak even with accurate direct sums. A [narrow test perturbation](response.md) at 1.25 times the smaller Nyquist escaped that list. The conditional bound and an independent direct sum now reject the changed filter. The bound depends on actual arithmetic and finite taps. Any change to either needs another check.

A missing last hop and a zero Hann weight can each hide a real sample. The [signed-file trial](file-spectrum.md) reports coverage and the zero-weight case separately. It checks adjacent cells to both endpoints and compares against time energy and a full transform. The minimum one-window workload remains an uncertain CPU comparison. Never infer tone amplitude, equipment response or spectrum-retention authority from one integral.

Discarding the last partial block or keeping only one block of overlap loses real output. The [convolution test](convolution.md) includes M greater than B, one-count changes in both channels and a complete ten-second body with a separate tail. The CPU crossover in this experiment does not justify a universal length rule. At 2049 taps even a large CPU saving came with a peak memory regression.

Follow-up at `b264509` on 2027-01-01 UTC separated [reconstruction uncertainty](band-model.md) from numerical error. The unequal-channel timing case reversed the favorable initial screening result. [Linked duplex cases](duplex.md) now distinguish possible ring occupancy from cumulative counts and unknown downstream delay. The trial stops before its peer in additional cases. The price of those checks rose as periods shortened. The native loop, qualification and physical evidence have not changed.

The [combined reference](chain.md) adds three checks after the private dry experiment. A change hidden by final quantization still invalidates the source. Delay units are separate for the FIR and converter. A blocked reference pipe no longer defers interruption. The private sink excludes processed stages. Finite peak error and transient overshoot still block a protective ceiling.

The [lookahead comparison](lookahead.md) distinguishes per-update, aligned-period and sliding-period costs. The lowest count on one input did not imply the smallest burst or the shortest elapsed tail. No limiter or transfer change follows.

The [two-pass trial](targets.md) retains failed alias and target checks. A peak beyond the final complete loudness hop can still disqualify an output. A changed set of gated blocks can move the achieved value. An unknown allowance remains a refusal even if all stored and reconstructed values fit. The longer peak loop now checks interruption during reconstruction.

The [seating study](seating.md) rejected both candidates despite better average errors when one withheld ear worsened. The filter checks separately expose a loss on the quieter side and a peak still above full scale after a reduction. Every result remains synthetic and unqualified.

The [six-channel trial](bass.md) shows that an exact digital sum still permits overload after redirection. Polarity and delay can agree at one test frequency. The spatial trial separately flags total cancellation on mono fold-down. Physical routing, acoustic return and the two cached crossovers require independent evidence.

The [changing echo experiment](echo.md) exposed a blocked report on SIGINT, degradation on clipping, a path outside the fitted delays and contamination from updating during overlap. Known labels and generated clocks are essential to the favorable result. No clean reference or raw microphone input was acquired from the owner.

The [blind overlap trial](overlap.md) hides reference labels until after adaptation. A path change and a wanted signal produced the same two observed channels. The rule trained on both. Reject it even if its error after the path change is small. A reference available only to the scorer cannot inform an online decision.

A zero-length frame in a well-formed packet passed the original reference check. The [loss comparison](seek.md) now requires its exact declared position and checks unaffected regions. Full duration did not guarantee the original samples, even after an apparently successful seek. Keep the per-decoder evidence and the four encoder precision failures.

The [bounded worker trial](batches.md) checks guard positions and owner and process clocks together. Every pooled comparison spent additional CPU and reached a higher maximum peak RSS. Even a lower group median can hide a higher p99. A threshold on concurrent jobs does not establish a limit on total runtime threads.

The first [heap report](allocations.md) accepted a different target with matching counters. Require the executable path, build mode and size as well as a known-output replay, consistent site totals and direct subprocess checks. One automatic profiler invocation launched the target five times. Its elapsed time cannot stand in for a single analysis. Resident-memory observation also had a measurable cost.

A plausible allocation saving had no measurable peak heap benefit. The [single-buffer test](reuse.md) now checks the actual allocation site before timing. A substitution had previously passed with correct totals. The trial kept the final short block and every tested refusal yet increased median paired CPU for both targets. Retain the original implementation.

The [snapshot trial](snapshot.md) compared the same consumer on success and failure. Lower median CPU for a valid preview was consistent with a higher maximum peak RSS on the first invalid word. Keep both negative controls and the failed duplex tail check.

Copying whole validated blocks delayed work on untouched pages but increased the cost of successful reads. The [follow-up](snapshot.md#copying-validated-blocks) included one frame either side of each boundary, an invalid final word and interruptions. Preserve the failed p95 check on the first invalid word even though memory stayed within the limit.

A sign error may precede a raw marker in the same block. The [range trial](snapshot.md#signed-24-bit-range-and-carrier-order) still scanned that entire original block on a sign error. It matched the reference for both error orders. Its median CPU saving on preview could not establish the required reduction. Retain the first invalid word, the calculation interruption with a major fault and the unchanged control.

A peak and a semantic comparison both missed changes in the [dry review cases](dry-review.md). Require the exact binding. The new checks run before simulated transfer and preserve primary and cleanup failures. Time waiting on the filesystem after negotiation remains unbounded. A stale response was initially accepted and the first challenge reached redirected output. The linked experiment now uses one temporary controlling terminal, rejects earlier responses and checks expiry across preparation, transfer and drain. This does not qualify human use.

In the [linked recheck](dry-review.md#expiry-while-rechecking-files), the original fixture could read more data after expiry even though it accepted zero frames. The guarded trial avoids starting another chunk or plan. A three-byte short return still left 32765 bytes to finish the current exact read. Preserve this case and the added polling cost. Neither guard bounds a blocked filesystem operation.

The debug build varied with its temporary directory, even where the code section matched. A [separate repeat](fixture-builds.md) compares every byte at a fixed path in independent namespaces before timing. Keep the ordinary builder's limitation, earlier failed comparisons and each build's costs visible. The repeated guards still increase CPU on selected workloads.

The guard at the start of a chunk could still finish a read after expiry or revocation. A [trial checking retries](retries.md) avoided further reads after the injected boundary on both source and plan. It bounded repeated interruptions and preserved the submitted bytes on successful splits. Keep file latency, the remaining race and measured cost failures open.

A zero energy field can conceal nonzero state. The [static filter checks](decay.md) now follow the existing 64-frame tail for two further samples and compare the full result to a separate rational calculation. The negative controls reject lost outputs of one and two subnormal units. No live filter or physical result follows.

## Carry forward the native reviews

The [original review](../review.md), [completeness check](../completeness.md), [reader-facing summary](../../audio/evidence.md#review-map) and [indexed findings](../../corpus/reviews.jsonl) retain the original evidence. For a specific issue run `python3 -B tools/corpus.py show reviews-c2`, then inspect its actual paths and task links. The table below identifies the additional quality obligations.

| Native findings | Failure to prevent | Required quality behavior |
| --- | --- | --- |
| M1 M2 C2 S2 | A different front end, partial channel edit or stale identity bypasses a guard | Q06 Q16 use the same typed plan, full identity and recovery order. A single owner controls transfer. |
| M3 C4 F3 F5 | A format label masks a changed alignment, time base or precision | Q01 Q02 Q06 Q07 Q10 keep exact source units, independent counts, immutable bytes, checked buffers and explicit clock conversion. |
| M4 C3 | A new option changes an existing status row or opens a device | Q01 preserves both checker consumers. Test offline failure paths and both original status traces. |
| M5 S4 | A file import changes a live setting or damages a destination | Q06 Q10 keep review, EQ, listening profiles and render plans separate. Validate new-file semantics and late failures. |
| M6 C7 S5 S6 | A feature depends on the desktop or a development archive becomes a release | Q01 Q17 test isolation, ordinary-user behavior, component identity, package evidence and all advertised routes. |
| C1 S1 | Review and eventual output disagree, especially after a gain or asset change | Q06 Q09 Q16 bind the exact rendered samples, actual route, headroom, return and independent authority. Recheck before transfer. |
| C5 S3 | A metric is mistaken for calibrated latency or a diagnostic records private content | Q02 Q11 Q12 Q14 Q17 separate short summaries, consented references, calibration, repeated tests and physical claims. |
| C6 | Cached EQ, filter or crossover settings conceal a driver discrepancy | Q08 Q11 Q12 require signal measurement, restoration and source-level investigation. Preserve stock and candidate results separately. |
| F1 F2 F6 | A slow worker, event burst or UI disconnect stalls the transfer or cleanup | Q15 Q16 retain cancellation, progress and drain per direction. Coalesce presentation only. Never skip a guard event. |
| F4 | A batch benchmark is mistaken for end-to-end delay | Q15 Q16 report total CPU, work per period, lookahead, negotiated buffering and calibrated round trip separately. |

## Additional findings

| Indexed review | Decision in this plan |
| --- | --- |
| `reviews-completeness` | Preserve stale-source refusal, private capture, mirror state, component qualification and the panel gate. Continue offline work independently. |
| `reviews-safety-runtime` and `reviews-safety-transport` | Keep authority specific to the input, processing, destination, settings and resulting bytes. Recheck before samples. Retain primary and cleanup failures. Never process an optical burst as PCM. |
| `reviews-safety-release` and `reviews-measurement-record` | Freeze artifacts, scope, licenses, notices and actual environments. Keep separate versioned measurement records, aggregate-only output and private storage. A disposable rehearsal cannot close a distribution gate. |
| `reviews-algorithms` and `reviews-cpu` | Preserve the native control and recovery fixes. Use checked integer arithmetic, chunked source verification, bounded exact pruning where applicable and a scalar oracle. Compare the entire workload. |
| `reviews-threading` | The [worker tests](../../performance.md#when-workers-help) improved elapsed time only for the larger batch and increased CPU. Require an independent case before adding workers. |
| `reviews-kernel` | Retain both checker processes, the stock anomalies and [candidate status](../../kernel.md). A new offline method supplies no boot, resume or model evidence. |
| `reviews-aegis` | Preserve [the existing rules](../aegis-audit.md). Keep interface documentation, research, tests and qualification current. A rule match is distinct from a verified behavior. |

## Review passes

### Pass one on 2027-01-01 UTC

Two independent read-only reviews compared the draft to the actual source. The first examined math, portability and performance. The second examined user authority, privacy, physical safety and package qualification. These were specification defects or missing acceptance criteria. No new device trial or live DSP implementation took place.

| Finding | Resolution and verification |
| --- | --- |
| The current PCM configuration parser queries ALSA. The material reader expects a prevalidated format. Generic live flags are handled early. | Specify dispatch on the original first argument, shape and option rejection, ordered validation before file access, and a clear snapshot boundary. Trace metadata, failed attempts and output writes with a separate no-device policy. Verify cancellation and pipe failure separately. |
| A rounded-up measurement count can admit a short loudness window. | Require an integer duration comparison against the original input in addition to aligned availability. Independent arithmetic checked one frame either side and exactly at 400 ms, 500 ms and 3 s for 88.2 and 96 kHz. The short source fails the duration test even when it fills the converted frame count. |
| Hann mirror overlap can bias a coherent tone. | Reject unresolved amplitude and zero window gain. A direct DFT reproduced 0.5 and 1.5 at the highest positive bin of a nine-point Hann for a unit cosine and sine. Bin 2 returned 1 for both. Keep spectral power independent. |
| Integer carries, clock units, quantizer margin and protective peak comparisons needed exact scope. | Add three constant S32 vectors. Recalculate one-LSB cases at each rate. Preserve rational delay and explicit clock origin. Limit the extra 1.5 LSB reserve to dithered reduction. Require a qualified peak allowance after quantization. State Linux amd64 packaging scope. |
| The private output request lacked a distinct confirmation and parent binding. | Specify the [export contract](design.md#private-file-export) using a fresh private terminal review, the actual bytes, parent identity, exclusive creation and path-free errors. Add changed-parent and partial-output cases. |
| A withdrawn token or incidental text could undermine private research. | Require a local byte binding, explicit retention and withdrawal, a closed public vocabulary, private marker tests and human approval. |
| Revocation could leave submissions or buffered output unaccounted for. | Check each transfer and drain boundary. Limit in-flight work and report queued and accepted frames separately from downstream uncertainty. |
| The quality matrix had no exact relationship to native qualification. | Freeze the scope and identify [matching cells](measurement.md#distribution). Reject contradictory results and missing methods. Require reviewed supersession. |

An additional maintenance check found that removing a shared citation from one guide or changing a quality task could still leave the index green. Public fixture tests reproduced the issue. The updated `check --complete` command checks each guide collection, task and requirement correspondence, prerequisites, cycles and the index coverage of all Q tasks. The first run against the project revealed that Q17 had no entry. `quality-delivery` now links it to the proposed release evidence. This check validates structure. The scientific interpretation still needs review.

An old result could be counted even when the artifact was stale. The checker also accepted an out-of-order record and a symlink in place of a file. Count only current passes toward coverage, check clean state separately and preserve every failure in order. A consistent record alone cannot prove an appended trial was retained. Check a separately frozen digest and expected coverage as well.

The [comparison tests](distribution.md#tests-and-limitations) first allowed omission of a planned route to shrink the native subtotal. A matching binary could stand in for the probe. Partial metadata checks also accepted extra requirements, a changed minimum version, missing or altered checksums and other mismatched package information. Count all planned and advertised routes, require a distinct probe and regenerate the complete expected control entries alongside the exact payload comparison. The all-pass native input is synthetic. No actual T01–T20 decisions changed.

### Pass two on 2027-01-01 UTC

A separate reviewer checked the revised set against the source, human guides, research records and native reviews. The second pass independently confirmed the integer bounds, rational delay, rate grid and 4439 indexing positions. The corrections below were incorporated before handoff.

| Finding | Resolution and verification |
| --- | --- |
| Rounded RMS cannot prove exact energy. | Use a non-shipping synthetic test of the same calculation, with canonical base-2^32 words. An independent arbitrary-precision example changed E by 2147483647 while changing the reported RMS by only about 8.43 × 10^−15 dB. Keep the v1 report private and bounded. |
| A full-buffer transfer can span several periods in the current driver. | Q16 explicitly names both block preparation and the transfer loop. Test requested and accepted counts when the boundary can accept the full buffer, including cancellation during the write, peer turn and drain. No one-period claim applies to current playback. |
| Final ceilings, output tails and parser precedence were ambiguous. | Q09 can begin independently but needs Q10 for final integer checks. Only test references may retain additional bounded tails. Require rejection before opening a sink. Distinguish a recovered short read from an incomplete extent, and bad numbers from double-dash options. |
| Five cited sources were missing from the development topic links. | Restore the hearing guidance, product reference, FIR and neural resampling references. New failing tests removed topic coverage or inserted an unregistered URL. The checker now follows citations in both directions within each collection. All 70 development citations and 68 user-guide citations resolve in a shared registry of 82 sources. |
| The research tooling changed the tested input digest. | Preserve the original and later digests with their scope in [progress](../progress.md#inputs-and-offline-verification). Use the actual staged inputs when resuming. |

The index contains 88 topics including all 25 original findings, ten later reviews and the 17-task quality plan. The [two-frame smoke test](tasks.md#first-delivery) was executed against the native CLI. It failed at the expected return-code assertion with the usage diagnostic. That result belongs to the original review. The [working tree](evidence.md#first-public-regression) now passes the same check. Standards conformance, physical trials and distribution qualification remain open.
