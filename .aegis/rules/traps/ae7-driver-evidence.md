---
id: ae7-driver-evidence
domain: correctness
type: trap
enforcement: advisory
hypothesis: Normalizing out-of-range CA0132 values or inferring signal behavior from enumeration hides support gaps.
prediction: A real kernel defect can disappear from diagnostics or a physical path can be incorrectly marked verified.
falsification: A mismatch with an independent control read or an untested physical feature marked confirmed invalidates the evidence.
expiry_sessions: 15
expiry_days: 60
created: "2026-12-31T21:27:13Z"
impact_weight: 1.0
tags: []
target_paths:
  - src/mixer.blood
  - src/status.blood
  - "docs/*.md"
  - README.md
  - "kernel/**"
  - tests/cli.py
  - src/levels.blood
  - tests/qualification.py
lineage:
  parent_id: null
  created_by: manual
  generation: 0
  siblings: []
---
## Do

Report raw values and ranges. Separate fixture results from device observations and physical tests.

Show the original value and metadata when they disagree. Avoid clamping or writing back invalid observations. Keep fixture results, device observations, operator tests and confirmed support separate in the compatibility matrix. A jack flag cannot identify the analog SB1521.

For a reproducible ALSA defect compare the installed implementation and upstream source. Keep Linux patches and regression checks separate from the MIT core. Distinguish a patch that applies from a built or hardware-tested kernel.

Run both Input Source and Wedge Angle regression checkers on actual fixture CLI output, with and without levels. Keep their expected exit codes for valid, out-of-range, missing and duplicate rows. Recheck each distribution, kernel, component and route independently.
