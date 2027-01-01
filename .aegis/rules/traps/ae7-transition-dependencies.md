---
id: ae7-transition-dependencies
domain: correctness
type: trap
enforcement: advisory
hypothesis: "Validating only start and end values can miss an unsafe mixer activation during a compound change or recovery."
prediction: "A route reloads the wrong crossover or reactivates Voice Focus with an invalid angle."
falsification: "A public fixture journal shows any such activation, including during rollback after a failed write."
expiry_sessions: 15
expiry_days: 60
created: "2027-01-01T00:10:10Z"
impact_weight: 1.0
tags: []
target_paths:
  - src/plan.blood
  - src/transaction.blood
  - src/effects.blood
  - src/recording.blood
  - src/speakers.blood
  - tests/route.py
  - tests/effects.py
  - tests/recording.py
  - tests/speakers.py
  - tests/sound.c
lineage:
  parent_id: null
  created_by: manual
  generation: 0
  siblings: []
---
## Do

Check the effective dependencies before each enabling write in the forward plan and the reverse journal. Disable dependent effects first and verify levels and route before unmuting.

Guard InFX and Voice Focus together with the Wedge Angle when active. Compare both crossover caches as they will stand when the driver reloads redirection. Permit explicit deactivation. Warn if a prior state cannot be safely reactivated, reject a promised return to it and report partial recovery. Exercise both request orders, stale guards and failures after each transition.
