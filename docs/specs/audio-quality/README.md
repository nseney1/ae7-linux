# Audio quality work for ae7-linux

**Proposed work, 2027-01-01 UTC.** The executable today has the [native command reference](../../commands.md). This directory describes the next development effort. No new gain, EQ, rendering, codec, device configuration or live audio permission follows from this plan.

Start by measuring a short, local stereo file without requiring a sound card. That gives every later processing stage the same test input, exact integer reference and privacy boundary. Keep the original audio path available. A listener who chooses no processing must receive the same PCM samples as before.

| Reader | Start with |
| --- | --- |
| Listener or package user | [Audio guide](../../audio/README.md), [headphone setup](../../headphone-quality.md) and [actual support](../../compatibility.md) |
| Researcher | [Evidence and open questions](research.md), [index format](../../corpus/README.md) and [measurement rules](measurement.md) |
| Implementer | [Plan](implementation_plan.md), [requirements](requirements.md), [design](design.md), [algorithms](algorithms.md) and [tasks](tasks.md) |
| Reviewer | [Review record](review.md), [native progress](../progress.md) and [prior findings](../review.md) |
| Next session | [Copyable prompt](prompt.md) |

## What would change for the listener

The first proposed command reports digital levels and possible channel or clipping problems in a file. It never adjusts volume or plays the file. Further milestones would allow a repeatable comparison of unprocessed audio with a stated change. A user could inspect the change, its latency, headroom, limits and return path before deciding whether to listen.

The primary setup is an original DT 1990 PRO 250 Ω with Dekoni Audio Elite Velour pads through the inner 3.5 mm socket of the SB1521. The observed stereo channel check supports that limited claim. We lack acoustic measurements of these headphones and pads on this path. No target curve or automatic correction is ready.

File size reduction, dynamic range compression, loudness normalization, EQ, spatial rendering and restoration are independent choices. A smaller file can contain the same samples. A compressor changes level over time. A learned system may generate missing content. These differences determine which evidence a new feature needs.

## Scope

This plan complements T01–T20. The [existing release checks](../progress.md#qualification) and owner permissions stay in force. The shared core stays in Blood with direct libasound and a generic CPU target. No daemon, desktop integration, automatic activation, third-party media or new dependencies are required for the first stage. Optional extensions wait for separate decisions and evidence.
