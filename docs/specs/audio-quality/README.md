# Audio quality work for ae7-linux

**Offline checkpoint, 2027-01-01 UTC.** The [command reference](../../commands.md#offline-analysis) now includes Q01 and Q02. See the [run evidence](evidence.md) for results, failures and remaining limits. Q03–Q14 are test-only experiments. No new gain, EQ, rendering, codec, device configuration or live audio permission follows from this plan.

The [reconstruction study](band-model.md) and [linked duplex trials](duplex.md) extend the first checkpoint. The former still shows a large disagreement with ideal sinc for some inputs. The latter measures additional work to stop before a ready peer and leaves downstream delay unknown.

Start by measuring a short, local stereo file without requiring a sound card. That gives every later processing stage the same test input, exact integer reference and privacy boundary. Keep the original audio path available. A listener who chooses no processing must receive the same PCM samples as before.

| Reader | Start with |
| --- | --- |
| Listener or package user | [Audio guide](../../audio/README.md), [headphone setup](../../headphone-quality.md) and [actual support](../../compatibility.md) |
| Researcher | [Evidence and open questions](research.md), [index format](../../corpus/README.md) and [measurement rules](measurement.md) |
| Implementer | [Plan](implementation_plan.md), [requirements](requirements.md), [design](design.md), [algorithms](algorithms.md) and [tasks](tasks.md) |
| Reviewer | [Stereo analysis comparisons](analysis-grid.md), [isolated reads](analysis-grid.md#isolated-reads-and-output-failure), [allocation measurements](allocations.md), [linked fixture builds](fixture-builds.md), [package comparison](distribution.md), [review record](review.md), [native progress](../progress.md) and [prior findings](../review.md) |
| Next session | [Copyable prompt](prompt.md) |
| Offline experiments | [Reconstruction and final integers](peak-budget.md), [full-length ideal reference](ideal.md), [rendering](rendering.md), [converter response](response.md), [meter comparison](meter-comparison.md), [signed file bands](file-spectrum.md), [full convolution](convolution.md), [filter decay](decay.md), [private dry output](private-delivery.md), [processed comparisons](chain.md), [lookahead cost](lookahead.md), [two-pass targets](targets.md), [reader costs](snapshot.md), [input buffer reuse](reuse.md), [bounded workers](batches.md), [external codecs](codec.md), [seeks and packet loss](seek.md), [duplex cancellation](evidence.md#one-period-trial), [dry plan checks](dry-review.md) and [partial file reads](retries.md) |
| Generated listening and capture tests | [Unseen placements and final words](seating.md), [speaker sums and ear signals](bass.md), [changing echo paths](echo.md), [blind overlap decisions](overlap.md) |

## What would change for the listener

`ae7 analyze pcm` reports digital levels and signed endpoint counts in a file. It never adjusts volume or plays the file. Further milestones would allow a repeatable comparison of unprocessed audio with a stated change. A user could inspect the change, its latency, headroom, limits and return path before deciding whether to listen.

The primary setup is an original DT 1990 PRO 250 Ω with Dekoni Audio Elite Velour pads through the inner 3.5 mm socket of the SB1521. The observed stereo channel check supports that limited claim. We lack acoustic measurements of these headphones and pads on this path. No target curve or automatic correction is ready.

File size reduction, dynamic range compression, loudness normalization, EQ, spatial rendering and restoration are independent choices. A smaller file can contain the same samples. A compressor changes level over time. A learned system may generate missing content. These differences determine which evidence a new feature needs.

## Scope

This plan complements T01–T20. The [existing release checks](../progress.md#qualification) and owner permissions stay in force. The shared core stays in Blood with direct libasound and a generic CPU target. No daemon, desktop integration, automatic activation, third-party media or new dependencies are required for the first stage. Optional extensions wait for separate decisions and evidence.
