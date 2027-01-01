---
id: ae7-optical-destinations
domain: correctness
type: trap
enforcement: advisory
hypothesis: "An analog playback request can reach an unintended optical destination and a digital reservation can displace an existing mirror."
prediction: "A probe or transfer changes optical behavior before the requested route is reviewed or a decoder is ready."
falsification: "A simulated playback open proceeds with a known active or changed mirror, an encoded write follows loss of decoder lock, or a production archive accepts the simulated receiver."
expiry_sessions: 15
expiry_days: 60
created: "2027-01-01T00:10:10Z"
impact_weight: 1.0
tags: []
target_paths:
  - src/audio.blood
  - src/pcm.blood
  - src/optical.blood
  - src/carrier.blood
  - src/receiver.blood
  - src/reference.blood
  - src/speakers.blood
  - src/measure.blood
  - tests/optical.py
  - tests/pcm.py
  - tests/build_receiver.py
  - tests/receiver.blood.in
  - packaging/build.py
lineage:
  parent_id: null
  created_by: manual
  generation: 0
  siblings: []
---
## Do

Bind the IEC958 mirror to every playback review. Recheck before reserving a PCM device and under transfer locks before sending data. Reject active mirroring on independent paths. Keep probes lock-free.

Require explicit receiver confirmation for stereo tests. Validate complete carrier frames and current decoder mode for passthrough. Stop on loss of lock. Restore only owned changes after closing streams. Keep test receiver implementations out of production. Exercise analog paths, digital probes, split bursts and receiver changes on fixtures.
