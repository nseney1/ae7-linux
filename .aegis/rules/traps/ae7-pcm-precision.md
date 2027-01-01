---
id: ae7-pcm-precision
domain: correctness
type: trap
enforcement: advisory
hypothesis: Using the PCM container width as effective precision or keeping fixed 48 kHz timing hides errors in wider transfers.
prediction: "A successful configuration can conceal bad sample alignment, pitch, peak or channel order."
falsification: "A signed edge vector differs, a short transfer loses a frame, or a probe is reported as measured output."
expiry_sessions: 15
expiry_days: 60
created: "2026-12-31T22:06:05Z"
impact_weight: 1.0
tags: []
target_paths:
  - src/pcm.blood
  - src/audio.blood
  - src/pcm_tests.blood
  - tests/pcm.c
  - tests/pcm.py
  - docs/specs/tasks.md
  - src/format.blood
  - src/samples.blood
  - src/signal.blood
  - src/ready.blood
lineage:
  parent_id: null
  created_by: manual
  generation: 0
  siblings: []
---
## Do

Distinguish storage width, source alignment, subformat, reported bits and measured performance.

Drive frame sizes and deadlines from the validated stream. Test signed extremes, channel order, short transfers, timeout and cancellation on fixtures. Bound buffers before the transfer loop. Check bytes and XRUNs before claiming a speedup. Keep configuration probes free of starts and sample transfers.
