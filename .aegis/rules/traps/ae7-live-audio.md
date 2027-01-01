---
id: ae7-live-audio
domain: correctness
type: trap
enforcement: advisory
hypothesis: A test or route change can start audio or overwrite a concurrent mixer change.
prediction: Tests could activate live audio or rollback could overwrite another client.
falsification: "A fixture trace that reaches a real device, a changed value after preview or a rollback overwriting another client disproves the safety boundary."
expiry_sessions: 15
expiry_days: 60
created: "2026-12-31T21:27:12Z"
impact_weight: 1.0
tags: []
target_paths:
  - "src/*.blood"
  - "tests/*"
  - Makefile
  - docs/testing.md
lineage:
  parent_id: null
  created_by: manual
  generation: 0
  siblings: []
---
## Do

Obtain explicit approval before live writes or opening streams. Use fixtures for automated tests.

Keep automated writes and PCM tests on simulated devices. Before a real mixer change, stream open, gain increase, service interruption, firmware change or kernel installation, obtain owner approval for the specific action. Preview by default. Never raise gain or boost implicitly.

Check identity, the full control key, type, range, access and current values. Read each write back. On failure restore in reverse order only while identity and ownership of each value still hold. Report conflicts and partial restoration.
