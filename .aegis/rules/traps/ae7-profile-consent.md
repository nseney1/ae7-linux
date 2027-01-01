---
id: ae7-profile-consent
domain: correctness
type: trap
enforcement: advisory
hypothesis: A saved profile or refreshed preview can silently change what the user approved.
prediction: "A stale selection can affect a replacement card, a different level or a newly selected capture source."
falsification: "Changing the plan, device or profile after review still permits the old action to run."
expiry_sessions: 15
expiry_days: 60
created: "2026-12-31T22:06:06Z"
impact_weight: 1.0
tags: []
target_paths:
  - src/profile.blood
  - src/plan.blood
  - src/transaction.blood
  - "panel/**"
  - "tests/profile*.py"
  - docs/specs/design.md
  - src/review.blood
  - src/expect.blood
  - src/files.blood
  - tests/route.py
  - tests/effects.py
lineage:
  parent_id: null
  created_by: manual
  generation: 0
  siblings: []
---
## Do

Bind confirmation to one immutable operation and reject changed inputs. A profile never grants authority.

Keep EQ v1 scoped to its ten bands. Validate bounded, versioned data before planning. Preserve existing files. Recheck identity, values, guards and requested stream parameters. Test stale previews, cancellation, failed restoration and privacy of capture summaries. A newer user choice must survive rollback.
