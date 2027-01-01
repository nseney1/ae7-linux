---
id: ae7-public-docs
domain: maintainability
type: invariant
enforcement: gate
hypothesis: "The public CLI, manuals and packaged guides can drift when a command, default or recovery path changes."
prediction: "A reader follows an obsolete option, overlooks a live effect, or cannot find the installed guide."
falsification: "A command signature, confirmation requirement, manual or local guide link disagrees with the built interface."
expiry_sessions: 15
expiry_days: 60
created: "2027-01-01T01:25:09Z"
impact_weight: 1.0
tags: []
target_paths:
  - "src/*.blood"
  - integration/README.md
  - packaging/README.md
  - "integration/*.blood"
  - README.md
  - CONTRIBUTING.md
  - Makefile
  - package.blood
  - docs/commands.md
  - docs/design.md
  - docs/testing.md
  - "packaging/man/*.1"
  - "packaging/debian/*"
  - packaging/build.py
  - packaging/test_package.py
  - packaging/Makefile
  - packaging/version.awk
  - tools/check_docs.py
  - tests/test_check_docs.py
  - tests/reproducible.py
  - tests/package_lifecycle.py
  - tests/package_runtime.py
forbid_ast:
  calls:
    - filecmp.cmp
    - filecmp.cmpfiles
lineage:
  parent_id: null
  created_by: manual
  generation: 0
  siblings: []
---
## Do

When changing a public request, update its help, examples, confirmation and recovery notes, installed manual and changelog together. Review packaged paths and the independent desktop guide. Keep preview examples free of live effects. Preserve the separate live-audio rules.

Compare document and package bytes directly. Avoid filecmp.cmp and cmpfiles, which can reuse a result for matching file metadata.

Run make check-docs on the offline build. Exercise changed examples with the fixture CLI. Run make test-desktop for adapter changes and test the affected archives. Investigate drift instead of copying output over reviewed text.
