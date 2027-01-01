---
id: ae7-private-audio
domain: security
type: trap
enforcement: advisory
hypothesis: "Audio samples or unrelated client identifiers can escape a diagnostic or survive an interrupted recording."
prediction: "A meter produces an artifact, a graph dump appears in logs or capture is published to a replaced path."
falsification: "A public test finds a private canary in output, an unintended file, a replaced target overwritten, or an unreported incomplete recording."
expiry_sessions: 15
expiry_days: 60
created: "2027-01-01T00:10:10Z"
impact_weight: 1.0
tags: []
target_paths:
  - src/recording.blood
  - src/files.blood
  - src/measure.blood
  - src/marker.blood
  - integration/desktop.blood
  - tests/recording.py
  - tests/measure.py
  - tests/desktop.py
lineage:
  parent_id: null
  created_by: manual
  generation: 0
  siblings: []
---
## Do

Keep meter and measurement data in memory and report only necessary aggregates. Never retain desktop graphs or print unrelated clients. Require explicit current consent for recording.

Bind the destination directory and recheck its identity. Create a private, exclusive output only after successful transfer and cleanup. Report late failures, including incomplete output. Preserve existing files, aliases and replacement paths. Test cancellation, directory changes, private text canaries and write, sync and close failures.
