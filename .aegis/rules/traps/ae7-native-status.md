---
id: ae7-native-status
domain: correctness
type: trap
enforcement: advisory
hypothesis: ALSA name lookup or default plugins can open the wrong device or request write access during status.
prediction: The trace can show a writable open, a PCM stream, a socket or a different card.
falsification: A trace showing an unexpected open or ioctl despite numeric local hardware configuration requires reviewing the call path.
expiry_sessions: 15
expiry_days: 60
created: "2026-12-31T21:27:10Z"
impact_weight: 1.0
tags: []
target_paths:
  - package.blood
  - "src/*.blood"
  - tests/cli.py
  - tests/isolation.py
  - tests/trace_tests.py
  - integration/desktop.blood
  - tests/isolated_transfers.py
lineage:
  parent_id: null
  created_by: manual
  generation: 0
  siblings: []
---
## Do

Use only a verified numeric read-only hardware control for status. Verify with make isolation.

Match both PCI pairs and the same card's CA0132 codec. Revalidate the numeric card after opening it. Use direct libasound FFI with a private hardware configuration. Keep shell commands and desktop clients outside the core. Enumerate PCM through the control handle. Bound event waits and handle hangup.

Exercise missing, swapped, renumbered and ambiguous hardware through the public CLI. Run make isolation on an authorized read-only host after changing the audio path. Record missing host evidence explicitly.

Check the exact invocation, libraries and descriptor ownership for each status, level, preview and optional comparison trace. Reject failed forbidden attempts too. Treat differing before and after snapshots as a failure and retain a bounded diagnostic.
