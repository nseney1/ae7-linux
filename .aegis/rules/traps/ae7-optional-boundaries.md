---
id: ae7-optional-boundaries
domain: correctness
type: trap
enforcement: advisory
hypothesis: Bundling optional desktop or system integration can make the native CLI depend on privileged or graphical components.
prediction: A CLI-only installation could require a service or alter unrelated card defaults.
falsification: "The independent package brings desktop dependencies, loads drivers, needs runtime privilege or changes another card."
expiry_sessions: 15
expiry_days: 60
created: "2026-12-31T22:06:07Z"
impact_weight: 1.0
tags: []
target_paths:
  - "packaging/**"
  - "panel/**"
  - "integration/**"
  - tests/reproducible.py
  - docs/specs/requirements.md
  - tests/desktop.py
  - tests/package_runtime.py
  - Makefile
  - tests/build_receiver.py
  - tests/package_lifecycle.py
lineage:
  parent_id: null
  created_by: manual
  generation: 0
  siblings: []
---
## Do

Keep optional packages separate from the unprivileged ALSA core.

Inspect each archive and its dependencies. Verify reproducibility and extraction per component. Preserve other cards and user files across authorized lifecycle tests. Headless operation stays available with every integration absent. Keep kernel and firmware changes out of application packages.
