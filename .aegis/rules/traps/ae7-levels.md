---
id: ae7-levels
domain: correctness
type: trap
enforcement: advisory
hypothesis: Raw slider maxima and enum positions can represent very different gains on the AE-7.
prediction: Equating raw maxima with unity or assuming gain index zero is Low can consume headroom or activate the wrong gain.
falsification: "A reference plan proceeds with an unknown scale, a changed gain label or an unreviewed positive level."
expiry_sessions: 15
expiry_days: 60
created: "2026-12-31T22:06:00Z"
impact_weight: 1.0
tags: []
target_paths:
  - src/main.blood
  - src/route.blood
  - src/levels.blood
  - tests/cli.py
  - tests/route.py
  - docs/headphone-quality.md
  - docs/specs/tasks.md
  - src/reference.blood
  - src/review.blood
  - src/plan.blood
  - src/speakers.blood
  - src/measure.blood
  - tests/reference.py
  - tests/speakers.py
  - tests/measure.py
lineage:
  parent_id: null
  created_by: manual
  generation: 0
  siblings: []
---
## Do

Resolve mixer dB and gain labels from current metadata. Keep raw values and flag unknowns.

Verify the actual Master, Front and affected channel levels before a headphone reference. Include the return path and input boost in review when relevant. Preserve attenuation and avoid automatic gain increases. Report control dB separately from measured sound pressure. Test differing unity points, missing scales and reordered labels through public previews.
