# Revised implementation plan

**Start here.** The project is a local development build. The current objective is a dependable native headphone path for the AE-7 and SB1521, then the remaining analog, digital, DSP, kernel, panel and distribution work. This plan revises [P0](plan-for-review.md) using [four reviews](review.md). It is a proposal for the next implementation session. The [compatibility matrix](../compatibility.md) is the support record.

| Document | Purpose |
| --- | --- |
| [Completeness review](completeness.md) | Original objectives, resolved omissions and remaining qualification work |
| [Requirements](requirements.md) | Observable outcomes, permissions and evidence needed for acceptance |
| [Design](design.md) | Shared interfaces, state transitions, isolation and failure handling |
| [Tasks](tasks.md) | Execution order, first failing behaviors, dependencies and verification |
| [Handoff](handoff.md) | Exact workspace, commands and paste-ready next-session prompt |
| [Headphone research](../headphone-quality.md) | DT 1990 Pro assumptions, AE-7 gain, format and DSP evidence |
| [Hardware guide](../testing.md) | Commands available in the current build and operator procedures |

## What to deliver first

**The first change** will preserve the two kernel checkers while adding opt-in read-only dB diagnostics. Feed the real fixture CLI's status into both checkers. Exercise different unity points for Master and Front, an unavailable scale and a competing client. Keep the existing raw control rows intact. Show levels without opening a stream. Permit only the necessary read-only metadata operation in the trace verifier. See T01–T02.

**The first CLI release candidate** should provide native operation with verified hardware selection, level-aware review, controlled recovery, accurate PCM metadata, short stereo, analog capture and duplex tests, and a repeatable DT 1990 Pro reference. Include the tested headphone socket and observed formats in the release notes. Gate each additional feature on its own evidence. Preserve unverified targets in the matrix.

## Changes to the original roadmap

| Original phase | Revised work | Reason |
| --- | --- | --- |
| Discovery | Preserve discovery, event and isolation behavior. Add dB reporting first. Keep negotiated metadata in applied probes. | An ALSA volume maximum can represent positive gain. Status cannot open PCM to inspect a negotiated stream. |
| Control | Extract typed decisions before adding more controls. Bind the final confirmation and recovery to the same operation. | Cross-invocation drift and return-path dependencies affect hearing safety and competing clients. |
| PCM | Correct timing, progress and bounded buffers alongside wider transfers. Separate signal tests from probes and latency measurement. | Observed S32_LE configuration and small buffers do not establish effective precision, reliable transfers or latency. |
| DSP | Prioritize the measured headphone reference, then distinct music, gaming, film and monitoring comparisons. | Filter cache, presets and the actual signal can disagree. Preserve user preference separately from measurement. |
| Kernel | Investigate independently when stock evidence exists. Continue both existing candidates, investigate the filter and verify bypass separately. | No broad quirk changes, untested register edits or blanket claims of Direct Mode. |
| Panel | Design shared contracts now. Start the graphical client after the CLI hardware matrix passes its agreed scope and the UI dependency is approved. | Core correctness can be tested without a desktop. Expose only qualified live paths by default. |
| Distribution | Exercise CLI reproducibility throughout. Split optional components and give each a separate lifecycle check. | One package cannot qualify every configuration. |

## Priorities by impact and effort

Effort is relative. Blocked physical work does not stop unrelated offline work. A task with pending hardware evidence stays open for that evidence.

### Tier 1 — High impact, small scope

- **T01–T02** protect existing status consumers and add dB visibility. Target `src/main.blood`, `src/status.blood`, `src/mixer.blood`, `tests/` and kernel checker integration. Run the fixture CLI, trace replay, `make test`, `make lint` and read-only `make isolation` on an authorized host. Trace the existing watch and the new levels watch independently. M4, C1, C3.
- **T07 metadata portion** records PCM layout and uncertainty without sample transfer. Target `src/pcm.blood` and PCM fixtures. Test contradictory subformat and significant-bit metadata. The offline work can proceed once typed requests are defined. C3, M3.

### Tier 2 — High impact, multi-component work

- **T03–T06** establish the shared request, review, execution and recovery model in `src/`. Require no-action stale previews, duplicate-key rejection, verified reverse recovery and private profile tests before expanding live scope. M1–M2, M5, C1–C2, S1–S5.
- **T07–T10** complete the PCM path with bounded readiness, fair service, accurate packing, cancellation, privacy and measurement. Keep byte-for-byte fixtures and replayable clock tests alongside benchmarks. M3, C3–C5, F1–F5, S3.
- **T11–T13** validate direct and module output, effective processing, identified input and end-to-end latency. Use [the listening protocol](../headphone-quality.md). Obtain separate permission at each live step. C1, C5–C6, F4.

### Tier 3 — Specialized hardware and release work

- **T14–T16** validate speakers and receiver modes, and pursue focused Linux fixes in `kernel/`. Run source comparison, regression checks and approved boot trials separately. Receiver tests need a compatible decoder. C5–C6.
- **T17–T20** deliver the native panel, performance checks, distinct packages, optional integration and distribution qualification. Check the CLI alone and with each optional component. M1, M6, C7, S5–S6, F6.

## Decisions and remaining gates

- Preserve Blood 0.0.29, Clang 19, libasound and the existing userspace/kernel licensing split. Provider choice for GUI, measurement hardware, codecs or new libraries remains open until evaluated and authorized. No new dependency is needed for the first milestone.
- Final review must travel with the operation. The proposed CLI adds a confirmation step to live operations in the unreleased build. Keep previews scriptable. Provide an explicit reviewed-plan path for automation and document the compatibility change before adoption. The file itself grants no permission.
- Compare headphone gains only if needed, under load, after verifying the actual model, pads, current levels and physical setup. No automatic profile gain increases. No unconditional 96 kHz conversion. No claim that disabling OutFX selects Creative Direct Mode.
- Keep the CLI hardware qualification gate for the panel. Record unavailable equipment, open questions and unsupported cases separately. Resolve incomplete matrix scope with the owner before declaring that gate passed.
- Keep API design and tests independent of live access. No approval for live audio, installs, publication or more rule creation carries into the next session.
