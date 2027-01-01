---
id: ae7-evidence-current
domain: correctness
type: invariant
enforcement: gate
hypothesis: "A changed driver, measurement or source can leave a stale support claim, file reference or implementation task."
prediction: "Fixture results are mistaken for hardware support, old numbers apply to a new artifact, or a research lead becomes a default."
falsification: "A citation, release scope, artifact, date, review finding or negative result is missing from the relevant evidence and guide."
expiry_sessions: 15
expiry_days: 60
created: "2027-01-01T01:25:10Z"
impact_weight: 1.0
tags: []
target_paths:
  - "docs/corpus/*.jsonl"
  - docs/corpus/README.md
  - "docs/audio/*.md"
  - "docs/specs/*.md"
  - "docs/specs/audio-quality/*.md"
  - docs/specs/qualification.json
  - docs/compatibility.md
  - docs/performance.md
  - docs/headphone-quality.md
  - docs/kernel.md
  - "kernel/*.patch"
  - "kernel/check_*.py"
  - "kernel/test_*.py"
  - kernel/verify_candidates.py
  - tests/qualification.py
  - tests/qualification_tests.py
  - tests/analysis_workers.py
  - tests/benchmark.py
  - tests/isolation.py
  - tests/isolated_transfers.py
  - tools/corpus.py
  - tests/test_corpus.py
forbid_ast:
  calls:
    - os.path.getmtime
    - os.path.getctime
lineage:
  parent_id: null
  created_by: manual
  generation: 0
  siblings: []
---
## Do

Update the compatibility matrix, matching qualification records and task status with the tested build and scope. Keep failed and historical results. Label fixtures, observation, measurement and support separately.

Use explicit retrieval and test dates. Never infer freshness from file modification or creation times. Recheck changed sources, dated limitations and the matching audio guide and corpus entries together.

Run make check-docs. Use make qualification and the relevant package and hardware checks for the claim. Reverify time-sensitive references before relying on them. Never advance a date, test result or support claim without new evidence.
