---
id: ae7-transfer-preflight
domain: correctness
type: trap
enforcement: advisory
hypothesis: "An ALSA map accepted before a temporary route change can be stale by the time event monitoring starts."
prediction: "Stable card and PCM identifiers can conceal changed channel positions at first transfer."
falsification: "A simulated map change during activation allows a start or sample transfer, or a guard failure leaks handles or loses the original failure."
expiry_sessions: 15
expiry_days: 60
created: "2027-01-01T00:10:10Z"
impact_weight: 1.0
tags: []
target_paths:
  - src/audio.blood
  - src/pcm.blood
  - src/format.blood
  - src/ready.blood
  - tests/pcm.c
  - tests/pcm.py
  - tests/sound.c
  - tests/isolated_transfers.py
lineage:
  parent_id: null
  created_by: manual
  generation: 0
  siblings: []
---
## Do

Keep the negotiated channel positions per direction. After activation subscribe to events, recheck endpoint identity, layout and all required guards, then check cancellation and invalidation before first start or data.

Reject a changed or newly unavailable map. Retain any stricter requirement for a known map. Exercise changes between negotiation and subscription, including duplex and route changes. Verify zero samples on preflight failure, closure before recovery and both primary and cleanup diagnostics.
