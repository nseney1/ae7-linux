# Audio quality tasks and acceptance gates

**2027-01-01 UTC.** See the [run record](evidence.md) for the exact build, first failures, commands, costs and limitations. [Native T tasks](../progress.md) and [hardware evidence](../../compatibility.md) retain their own status.

* **Q01–Q02 implemented and exercised offline.** [File analysis](../../commands.md#offline-analysis) is the sole new user command. Run `make test-analysis` and, where supported, `make isolation-fixtures`.
* **Q03–Q10 have test-only references.** Run `make test-quality`. The [bypass, rate and loudness trials](rendering.md) test finite synthetic inputs. The [meter comparison](meter-comparison.md) covers three source widths, high-rate filtering, hopped windows and fractional bands. The [signed-file band test](file-spectrum.md) adds a one-count change, a zero-weight sample, every transform size and matched costs for a generated ten-second source. The [finite convolution test](convolution.md) compares direct sums and unpartitioned overlap-add through the entire tail. It retains CPU and memory failures. The [private file test](private-delivery.md) binds only a generated dry pattern to one destination. The [in-memory chain](chain.md) compares final bytes and per-channel peaks after an explicit filter, optional linked dynamics, rate conversion and rounding. The [two-pass trial](targets.md) checks the achieved reading, final partial hop, aliasing, intermodulation and linked sidebands. Peak under-read, transient overshoot and missing conformance evidence prevent protective or processing claims. The [continuous reference, rounding and dither tests](peak-budget.md) include an ideal peak crossing after ties-to-even rounding. A [second reconstruction model](band-model.md) bounds numerical error separately from the difference to ideal sinc. Unequal-channel costs ruled out using the screening trial by default. The [full-length reference](ideal.md) extends the ideal model to ten seconds. The older finite estimate fell 12.146 dB below the ideal maximum on a deliberately reinforcing signal at 96 kHz.
* **Q11–Q14 have synthetic controls only.** Held-out fits, impulse routing, a coding surrogate and generated echo paths cannot establish acoustic, codec or speech performance. The [seating study](seating.md) adds uncertainty, a per-ear rejection and a realized filter check that catches changed peaks after rounding. The [speaker and ear trials](bass.md) check separate LFE, interacting paths, overload, mono loss and a complete generated dry return. The [external codec run](codec.md) adds exact comparisons for generated 16- and 24-bit FLAC, four 32-bit precision failures and separate Opus timing, loss and tandem measurements. No codec is part of the CLI. The [adaptive echo study](echo.md) checks exact aggregate errors against a clean generated target, including missing reference, clock and path changes. The [blind detector](overlap.md) failed 24 of 40 held-out trials. Real double-talk detection, speech and listening evidence remain open.
* **Q15 measured locally.** Keep the [costs and regressions](../../performance.md#file-analysis-cost) with their controls. No new optimization or real-time guarantee. Use `BLOOD_JOBS=2 python3 -B tests/quality_cost.py` after the device-free suite to repeat the Q03 and Q16 comparisons. The [expanded CPU audit](native-cost.md) retains raw observations and two failed reader variants. Two [further reader trials](snapshot.md) failed after including early and late rejections and repeating the initially promising result. [Block copying](snapshot.md#copying-validated-blocks) then failed on both target workloads despite matching every tested byte. A [signed-range trial](snapshot.md#signed-24-bit-range-and-carrier-order) preserved mixed-error priority but also missed both target CPU intervals. The 24-bit preview cost remains a regression. The [four lookahead methods](lookahead.md) reproduce direct maxima and expose different worst-case work per period. The [bounded worker trial](batches.md) rejects every pooled alternative on CPU and memory. Fallback occurs before dispatch. The [allocation study](allocations.md) reconciles Blood counters on all 26 files. Observer differences exceeded CPU or elapsed p95 limits on 21. Keep observation matched and profiling separate. [Retaining one byte buffer](reuse.md) reduced cumulative heap activity with identical measured live peaks. It missed 11 of 26 workload limits, including both target CPU intervals.
* **Q16 blocked.** The native simulation still exceeds a period. The [linked experiment](evidence.md#one-period-trial) stops before the peer on selected interruptions at increased CPU cost. The [linked trial at four rates](duplex.md) now bounds possible ring occupancy, exercises asymmetric readiness and records per-turn tails. The [linked dry trial](dry-review.md) refuses late graph or source changes and preserves simultaneous cleanup failures. File latency while holding a simulated stream remains unbounded. No physical queues, approved chain or live authority are established. The same trial checks fresh terminal consent and expiry through drain. A [further fixture check](dry-review.md#expiry-while-rechecking-files) stopped at the current chunk on expiry or SIGINT. A short read could still continue inside that chunk. The 4097-frame and maximum 24-bit comparisons missed CPU limits. Q16 still needs a human protocol, bounded setup and real measurements.
* **Q17 partial.** Two [fixture records](analysis-evidence-delivery.json) have a [bounded checker](measurement.md#proposed-evidence-format) that distinguishes clean and dirty sources, checks artifact identity and retains earlier failures. The [26-case analysis check](analysis-grid.md) replays the exact integer and digital level comparisons independently of the build. The [development package comparison](distribution.md) checks both payloads, the scoped native inventory, separate trial history and the grid. Run `make test-quality-packages` independently. Full quality and native release qualification remain open.

Below, proposed modules are potential locations for future delivery. Disposable executable sources use `tests/*.blood.in` and stay out of packages.

## Work register

After identifies **implementation** prerequisites. Q15 runs throughout. Start collecting the Q17 record with the first change. Complete Q17 for the advertised scope only after all its relevant tasks pass. A missing optional feature stays unavailable. Use the offline subset of Q04 for 48 kHz initially. The 88.2 and 96 kHz cases also require Q07. Q06 bypass and Q07 reference work can run before Q03. Any processed peak qualification requires Q03. Q09 begins with floating reference checks and finishes its integer acceptance after Q10. Test eligibility for each rate separately.

| Task | Requirement | After | Proposed area | Exit evidence |
| --- | --- | --- | --- | --- |
| Q01 | QR01 | Start | `src/main.blood`, `src/samples.blood`, `tests/analysis.py` | Read one validated stereo source without ALSA, network, services, side files or live flags |
| Q02 | QR02 | Q01 | `src/analysis.blood`, `tests/analysis.py` | Exact integer counts and independent per-channel peak and RMS |
| Q03 | QR03 | Q02 | `src/peak.blood`, `tests/peaks.py` | Reconstructed maxima with rates, phases, uncertainty and end handling |
| Q04 | QR04 | Q02 | `src/loudness.blood`, `tests/loudness.py` | Independent programme, momentary, short-term, range and unavailable cases |
| Q05 | QR05 | Q02 | `src/spectrum.blood`, `tests/spectrum.py` | Calibrated numerical spectrum, channel and power checks |
| Q06 | QR06 | Q02 | `src/render.blood`, `src/review.blood`, `tests/render.py` | Typed offline plan, exact bypass, memory bound and immutable rendered output |
| Q07 | QR07 | Q06 | `src/resample.blood`, `tests/resample.py` | Explicit conversion, checked counts, frequency response, delay and edges |
| Q08 | QR08 | Q03 Q05 Q06 | `src/filter.blood`, `tests/filter.py` | Fixed coefficients, realized stability, gain, phase, tail and error limits |
| Q09 | QR09 | Q03 Q04 Q06 | `src/dynamics.blood`, `tests/dynamics.py` | Verified fixed gain, compressor envelope and peak protection under separate policies |
| Q10 | QR10 | Q03 Q06 | `src/quantize.blood`, `src/files.blood`, `tests/export.py` | One authorized output, known quantization and all-or-reported-partial delivery |
| Q11 | QR11 | Q08 Q10 | `tests/headphone.py`, `docs/headphone-quality.md` | Held-out correction experiment and separate electrical, acoustic and listening results |
| Q12 | QR12 | Q07 Q08 Q10 | `tests/spatial.py`, `tests/speakers.py` | Layout, timing, one renderer, bass behavior and measured return |
| Q13 | QR13 | Q02 Q03 | `tests/codecs.py`, `docs/audio/codecs.md` | Separate fidelity, timeline, license and resource results per decoder or experiment |
| Q14 | QR14 | Q02 Q05 | `tests/restoration.py`, `tests/recording.py` | Consented reference, controlled corruption, speech, artifact and privacy results |
| Q15 | QR15 | Start | `tests/benchmark.py`, `tests/analysis_workers.py`, `docs/performance.md` | Paired generic CPU, memory, latency and quality checks against the appropriate control |
| Q16 | QR16 | Q06 Q10 Q15 | `src/audio.blood`, `src/signal.blood`, `src/ready.blood`, `src/transaction.blood`, `tests/isolated_transfers.py` | Exact offline chain accepted, live authority, all native recovery gates and scope-specific hardware results |
| Q17 | QR17 | Start | `tests/qualification.py`, `packaging/test_package.py`, quality evidence validator | Exact per-component and per-method records, attribution, qualified routes and exclusions |

For any chain add every enabled node and its dependencies to this table’s minimum. Q11 and Q12 can test synthetic measurements before physical evidence exists. Q13 and Q14 start with locally generated fixtures. Any future live trial for them goes through Q16, even when the offline experiment is complete. A proposed test file must join the offline suite when introduced. Keep any live steps out of default targets.

## First delivery

Build Q01 and Q02 together. Read [design](design.md#offline-analysis), [the integer method](algorithms.md#integer-reference), [the golden cases](algorithms.md#golden-cases) and [review dispositions](review.md). Inspect the real [argument handling](../../../src/main.blood), [file source](../../../src/samples.blood), [fixture tests](../../../tests/cli.py), [device boundary](../../../tests/sound.c) and [trace checks](../../../tests/isolation.py). Check all callers of the file reader. Follow the [Aegis procedure](../../../AGENTS.md) before edits.

**Baseline.** Rebuild and run the [native checks](../progress.md#inputs-and-offline-verification) inside a hardware-isolated environment. Verify both kernel checker processes on real fixture command output in ordinary and level-enabled modes before changing dispatch. On 2027-01-01 UTC at `89581660756d13b62d44e5203f0d14dcf5105534` the valid request below returned 1 with empty stdout and a usage error. CLI binary SHA-256 was `b43fba2acf845e061e8844cdfd3f47a54a9f7b5ced54c13e71534ec93a4abe4d`. Reverify at your actual checkout.

**Red.** The first public subprocess test preceded implementation. The following standalone smoke check deliberately expects the proposed success. The baseline CLI failed that assertion and the working build passes it. Keep test failures for syntax, device discovery, malformed output and wrong math distinct.

```sh
test ! -e /dev/snd && python3 -B - <<'PY'
import json
from pathlib import Path
from subprocess import DEVNULL, run
from tempfile import TemporaryDirectory

with TemporaryDirectory() as tmp:
    sample = Path(tmp) / "private-marker.pcm"
    sample.write_bytes(bytes(8))
    result = run(["./build/ae7", "analyze", "pcm", str(sample),
                  "48000", "S16_LE", "2"], stdin=DEVNULL,
                 capture_output=True, timeout=5)
    assert result.returncode == 0, (result.returncode, result.stderr[:160])
    assert result.stderr == b""
    assert len(result.stdout) <= 4096
    assert result.stdout.endswith(b"\n") and result.stdout.count(b"\n") == 1
    assert json.loads(result.stdout) == {
        "schema": "ae7.analysis.v1", "rate_hz": 48000, "format": "S16_LE",
        "frames": 2, "channels": [
            {"slot": slot, "zeros": 2, "positive_full_scale": 0,
             "negative_full_scale": 0, "peak_abs": 0, "peak_dbfs": None,
             "rms_dbfs": None, "state": "silence"} for slot in ("FL", "FR")
        ]}
    assert list(Path(tmp).iterdir()) == [sample] and sample.read_bytes() == bytes(8)
PY
```

**More failing cases.** Add the following groups before implementing the corresponding behavior. In the full test, require strict JSON, exact field sets and types, distinct keys and finite numbers. Parse the result separately from the independent reference. Use Python integers and high-precision decimal logarithms. Keep test data local, temporary and original.

In addition, test the exact result via a non-shipping Blood executable on synthetic cases. Use the existing [standalone estimator example](../../../tests/analysis_workers.blood.in) as a build pattern. Feed the same implementation and compare the [canonical energy limbs](algorithms.md#integer-reference) to independent integer sums for both channels. Check the one-unit change hidden by the dB tolerance. Keep that interface out of `ae7.analysis.v1`, ordinary diagnostics and packages. Verify the package manifest and CLI reject the test-only form.

| Group | Positive control | Negative or boundary check |
| --- | --- | --- |
| Request | Four declared rates, three source formats, minimum and maximum frames | Extras, missing operands, flags in any slot, wrong subcommand, leading zeros, invalid or out-of-range rate, zero or too many frames, unknown format. No discovery or review file. |
| File | Regular file without a header, exactly the declared bytes | Missing, unreadable, directory, FIFO, final symlink, partial frame, trailing byte, changed descriptor or size, first and last bad sign extension and IEC 61937 at start and a block boundary. No blocking. |
| Channels | Positive limit only on FR and negative only on FL, then swap | All-minimum S32, adjacent large integers, one LSB, one silent channel, long silence, asymmetric DC, mixed signs. No narrowing or unsigned absolute overflow. |
| Continuity | Lengths 4095, 4096, 4097 and the full 10 seconds | Nonzero last sample, tiny final chunk, positive partial OS read followed by success, early EOF and interrupted read. Preserve order and exact counts across accepted chunks. |
| Privacy | Same output for the same content with distinct private filenames | Marker in path, inaccessible source, broken stdout, cancellation and denied review flags. Require no content or marker disclosure, file mutation, output artifact, confirmation or service access. |
| Regressions | Current help, version, both status modes and checkers, file review and transfer fixtures | Preserve errors, stale-review refusal, raw row layout, checker return codes and exact PCM output. Run the desktop and package suites separately. |

**Green.** Dispatch the exact grammar before live flags and discovery. Reuse the current bounded reader only after explicit format and rate validation. Accumulate from the immutable snapshot once per sample, with exact integer bounds and no second full copy. Use one versioned summary and bounded diagnostics. Run the actual command from a different working directory. Keep the file path out of all diagnostics. Validate output failure with a real failing sink. Update usage, command reference, manual, changelog, test guide, matrix and both documentation collections in the same change.

**Independence.** Verify direct process dependencies and syscall behavior for success and errors. Use an isolated device-free environment with no desktop sockets or sound configuration. Include successful and failed attempts to open a control, PCM, device, proc sound card, graph socket or subprocess as trace failures. Create a separate no-device audit. The existing status validator requires one read-only control and its filter omits file metadata and writes. Cover pathname and descriptor metadata calls, failed calls, descriptor ownership and duplication, write destinations and process creation. Inspect file access and child execution against an explicit baseline. Use generated test data only. Reject unexpected writes, including attempted side files. Keep the separate existing status checks for the read-only control path. A clean trace demonstrates the tested invocation. It never extends permission to touch a device.

**Exit.** Run the new focused suite, the standalone smoke test, all offline tests, lint, help and version, documentation and qualification checks, both package suites and independent builds. Store hashes and dated evidence. Report Aegis outcomes using the rule IDs from the actual pre-edit scans. Close only the offline claim.

## Further deliveries

Each row specifies the first behavior that must fail before implementation and the additional result needed for acceptance. Agree the public interface, schema, error vocabulary and units for a new feature before writing it. Unqualified experiments should use a separate offline test entry point, as the native receiver fixtures do. Do not expose a working live switch for unfinished code.

| Task | First failing behavior | Additional acceptance |
| --- | --- | --- |
| Q03 | A synthetic phase-offset input has a known reconstructed maximum above its sample peak. Include an extremum near the last frame. | Check all [peak factors](algorithms.md#peak-estimation), direct convolution, independent high-rate reference, tails and a measured worst under-read. An unqualified method cannot provide a protective ceiling. |
| Q04 | A 399 ms segment has no complete integration window while the exact 400 ms case has one. | Exercise one source frame short, exact and one long at 400 ms, 500 ms and 3 s for each rate. Test both gates at equality and either side, two plateaus, short-term and range boundaries, silence and incomplete tails. No high-rate claim until Q07 and rate-specific method tests pass. Keep speaker weighting and LFE cases disabled until a validated map exists. |
| Q05 | One coherent tone and a DC signal detect wrong one-sided doubling. Include the unresolved top bin of an odd-length Hann, a zero-sum window and an incoherent padded bin. | Verify integrated linear power against time-domain energy and independent [DFT cases](algorithms.md#spectrum). Preserve channel isolation. Require a distinct request and consent before retaining detailed spectra. |
| Q06 | An empty plan must preserve all bytes and a modified last sample must invalidate the reviewed result. | Reject unknown, duplicate, cyclic, over-budget and incompatible nodes. Test repeated renders with fresh state, changed seeds, assets, order, tail policy and destination. Test the full-tail, aligned and over-limit [frame counts](design.md#render-plan) before any sink opens. No activation on status or profile load. |
| Q07 | A non-integer ratio and an impulse at a chunk boundary expose a wrong phase or an extra frame. | Match the [rate contract](algorithms.md#rate-conversion) for all phase and crop cases. Check the original-duration boundary at the Q04 window edges. Measure passband, stopband, alias level, drift, lookahead and CPU. |
| Q08 | A known impulse through one fixed filter must match a separately derived response. An unstable rounded coefficient must be refused. | Check DC, Nyquist, transient peaks, decay, group delay, internal overflow and fixed-state reset. Qualify any partitioned FIR against direct full convolution. |
| Q09 | A linked transient on one channel must yield the [declared gain law](algorithms.md#dynamics-and-normalization) on both. | Test the knee, zero, attack, release, lookahead, block tails, unobtainable target and disabled automatic gain. Then use Q10 to test final quantized overshoot. Compare with a matched dry reference. |
| Q10 | An occupied destination must survive a request unchanged. A new authorized dry export must be byte-identical. | Check [private export confirmation and parent identity](design.md#private-file-export), exact ties, dither sequence and channel separation, final ceiling, private ownership, partial writes, replacement, exhaustion, sync and close failure. Distinguish no file from an incomplete file. |
| Q11 | A position-sensitive synthetic null must resist an excessive inverse boost. | Reject an improvement limited to tuning data. Require measured electrical and acoustic evidence for a claim on the owner’s pair. Reserve any listener trial for a separate grant. |
| Q12 | A swapped ear, missing slot, opposite polarity, duplicate delay or a second spatial renderer must fail. | Admit only validated render metadata and assets. Test speaker feed and acoustic sum separately. Resolve the [driver crossover discrepancy](../../kernel.md#speaker-crossover-and-delay) before a hardware claim. |
| Q13 | An incorrect declared output length, level tag applied twice or lost channel must break the codec comparison. | Test authorized assets, exact lossless PCM, decoded delay, padding, tandem artifacts, bitrate, malformed metadata and loss recovery separately. Keep generated content labeled. No raw carrier processing. |
| Q14 | A clean reference must remain unchanged. Lost timing or a route change invalidates echo adaptation. | Verify near-end speech under double-talk, noise, clipping and gap experiments against held-out clean references. Include cancellation, withheld retention, source mismatch and interrupted export. |
| Q15 | An otherwise fast variant with one changed sample, missing guard or unreported worker cost must fail comparison. | Follow [measurement rules](measurement.md#performance-and-latency). Compare deterministic arithmetic, state continuity, work per period, total CPU, memory, startup and tails. Include cancellation. Avoid time assertions in CI. |
| Q16 | A changed channel map or stale graph after negotiation must permit zero samples. | Exercise every [consent boundary](design.md#consent-and-state-changes), short writes, drift, XRUN, revocation, queued data, removal and cleanup failures on fixtures. Cancel before open, after configuration, before the first sample, during a short transfer and during drain. Log requested and accepted frame counts independently, including a boundary willing to accept a full buffer. Cancel inside a write with both directions ready. Verify no subsequent data call or drain starts after cancellation is observed. Check queue disclosure. Require a separate approved live protocol before any device open. |
| Q17 | A valid old matrix paired with a changed artifact, optional feature or unlicensed reference cannot qualify the new scope. | Validate the [new record](measurement.md#proposed-evidence-format) with failure history, changed scope, missing methods, conflicting outcomes, withdrawn references and private canaries. Rebuild and compare independent archives, verify all notices and policies, and separately qualify each distribution, install, upgrade, removal and route. |

## Handoff after each increment

Record the actual source and tools, proposed or shipped grammar, changed behavior, first observed failure, independent reference, commands, positive and negative results, measured costs and unresolved dependencies. Keep the [review map](review.md), [guides and corpus](../../corpus/README.md), [compatibility matrix](../../compatibility.md) and [native progress](../progress.md) synchronized. A paused experiment needs a reproducible next step and a precise reason for its gate. Continue independent offline work.
