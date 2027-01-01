# Local Aegis audit, 2027-01-01 UTC

This audit covers ae7-linux in the existing development checkout. An independent agent reviewed the available conversation, implementation, simulated device boundaries, tests, packaging and 13 existing project rules. The owner approved four advisory traps and six extensions. Advisory mode, existing selectors, the local configuration, the live-audio rule, personas and deterministic invariant were preserved. The first pass promoted no rules. The later [maintenance pass](#maintenance-invariants) records separate owner approval.

## Findings and disposition

| New advisory | What could fail | Check that now exercises it |
| --- | --- | --- |
| `ae7-transition-dependencies` | Earlier switch writes and reverse steps can reactivate invalid Voice Focus or load a different crossover. | `tests/route.py` exercises the two request orders, valid and stale Wedge Angle, cache reloads, explicit deactivation, refused temporary reactivation and a failure after disabling. |
| `ae7-optical-destinations` | An analog stream could also be mirrored. A digital open can displace an active mirror. | `tests/pcm.py` exercises active and changed mirrors on playback and probes. `tests/optical.py` checks the separately linked simulated receiver, invalid carriers and loss of lock. |
| `ae7-transfer-preflight` | An endpoint can retain its identity when channel positions change during a route transition. | `tests/pcm.py` and `tests/speakers.py` change positions, availability and direction-specific maps between reservation and event subscription, and verify no transfer. |
| `ae7-private-audio` | Capture and graph diagnostics could retain private data or overwrite a changed destination. | `tests/recording.py`, `tests/measure.py` and `tests/desktop.py` check file ownership, late failures, aggregate-only results and unrelated client canaries. This was preventive coverage. |

## Existing advisories

| Rule | Change |
| --- | --- |
| `ae7-profile-consent` | Add review, expectation, file handling and actual route and effect test files. |
| `ae7-levels` | Add reference, review, planning, speaker and measurement implementations and related tests. |
| `ae7-pcm-precision` | Add format, sample, signal and readiness modules. |
| `ae7-optional-boundaries` | Add adapter and package runtime tests, rehearsal, test receiver build and Makefile. |
| `ae7-native-status` | Add comparison and isolated transfer coverage. Require exact trace policy, failed-attempt rejection and visible snapshot differences. |
| `ae7-driver-evidence` | Add CLI consumer tests, levels and qualification accounting. Require both checker processes against real fixture output, plus missing and duplicate cases. |

## First pass verification

Aegis 4.5.0 selected none of the 66 requested new rule/path pairs on the initial focused MCP scans. After the amendments it selected all 66, across 42 distinct paths. No mandatory omission was reported. The counts measure selection only. The advisory budget is three rules. The broad live-audio advisory no longer appeared among the three for `src/plan.blood`, `src/speakers.blood`, `src/audio.blood`, `src/pcm.blood`, `src/measure.blood`, `tests/route.py`, `tests/pcm.py` and `tests/cli.py` in this check. Review it directly for stream or control work. The owner's explicit approval requirements always apply.

```sh
aegis rule lint --json
aegis check .aegis/rules/traps/ae7-*.md
aegis scan src/audio.blood
aegis scan tests/sound.c
aegis status --compliance --json
aegis status --json
aegis rule promote --tier-check --dry-run --json
aegis rule promote ae7-live-audio --dry-run --json
```

The rules-only edit scan returned no relevant IDs. Aegis rejected an empty-ID outcome. The outcome using actual IDs returned by the pre-edit target scans was accepted as a claim with zero credit. Aegis reported one ignored user configuration key. No configuration was edited.

* The ten edited rules had no lint errors. Report-only lint still warned about simulated selection on each project trap, as it did on the earlier seven. The five pre-existing personas and the invariant retained their prior lint findings.
* The deterministic check had no applicable checks on the ten edited advisory files. It warned about eight expected test locations under `tests/`. The kernel and package tests live alongside their respective tools and run separately. At this point the rules were untracked. Comparing Git objects alone could not validate the edits.
* At 00:11 UTC all 11 AE-7 traps were served and had insufficient evidence (`n=0`). The tier dry run evaluated 16 rules and recommended no changes. A named dry run can preview a trap-to-invariant move. A manual transition needs its own owner decision. A claimed test outcome earns no automatic promotion. The initial pass covered local evidence only.
* The preserved SHA-256 digests are `05ea03c4a3ef474e2276a2910f804ae49e759d1107946e8b50df38dc508abc27` for `.aegis/config.json` and `d46a08acd9128e986a277c61338d042dec73b3f1de2c8bd2429f0a16690aaffe` for `AGENTS.md`.

## Maintenance invariants

On 2027-01-01 UTC the owner explicitly requested new rules and their promotion to keep project documentation and evidence current. The two rules began as advisories. Each named dry run showed a move from trap to invariant. Both named promotions succeeded. They are mandatory gates as of `8c5fd2054a4f28a9bf42be49014698d629775e72`. This was a manual owner decision. The other eleven project advisories remain advisory. No fitness credit or automated recommendation was used to justify the move.

| Rule | Aegis checks in selected Python files | Additional offline verification |
| --- | --- | --- |
| `ae7-public-docs` | Reject `filecmp.cmp` and `filecmp.cmpfiles` because matching metadata can reuse stale results. Compare exact contents. | `make check-docs` compares actual CLI signatures, options, manual sections and version, and checks local guide links. `make test-desktop` checks the standalone adapter. Archive tests verify installed bytes. |
| `ae7-evidence-current` | Reject `os.path.getmtime` and `os.path.getctime` as sources of test or citation dates. | The complete corpus check validates sources, paths, guide headings, citations and the task links of the 25 original findings. Qualification checks guard release scope, evidence links and artifact identity. |

The initial 11 focused probes selected neither new rule. Aegis withheld new mandatory rules while its base still pointed at the earlier HEAD. After the local rules commit, focused MCP scans selected the expected invariant on all 103 distinct paths checked. There were 57 selections of the documentation rule and 48 of the evidence rule. Two README files matched both. None of those individual scans omitted a mandatory rule. A combined scan of the index tool, tests and guides **did** omit `no-eval` at the slot cap. Focused Python and document scans returned the full set separately. Always inspect `omitted_mandatory`, split broad scans, and consult the live-audio rule before any work involving audio operations.

Initial promotion exposed two empty executable checks in lint. The first evidence instruction also exceeded the display limit. After adding the Python patterns and shortening the instruction, both rules passed lint. A disposable pair of Python fixtures calling `filecmp.cmp` and `os.path.getmtime` passed before the fix, then failed `aegis check --hook` with both rule IDs. Reading bytes and parsing dated records passed. Lint found zero gate violations on the 7 and 14 supported files respectively. Aegis has no AST check for the Blood, manual and research document formats. The tests and human review are necessary for those. All 13 AE-7 rules passed the rule lint checks. The original personas and `no-eval` retained their existing report-only findings.

```sh
aegis rule lint --json .aegis/rules/invariants/ae7-*.md
aegis scan src/main.blood
aegis scan tools/check_docs.py
aegis scan tools/corpus.py
aegis scan docs/specs/qualification.json
make check-docs
make test-desktop
make test-package test-desktop-package
python3 -B tools/corpus.py review --as-of 2027-01-01 --days 180
```

The dated review command is a read-only aid. Recheck the source and its edition before revising a timestamp. External content, meaning, measurements and published claims still need review. Local Git object checks reported no rule weakening against the original baseline, which had no committed binding rules. That comparison provides no independent approval or hosted CI result. See the [contribution procedure](../../CONTRIBUTING.md) for the release and hardware boundaries.

After adding the [quality plan](audio-quality/README.md) and [development topics](../corpus/quality.jsonl), another focused MCP pass selected the expected rules on all 114 applicable paths. The documentation rule appeared 58 times and the evidence rule 59 times. Three README files matched both. None of these individual scans reported a mandatory omission. The full index check now verifies both directions of citation coverage within each guide collection, the 17 task and requirement pairs, referenced prerequisites and dependency cycles. It can identify a stale link or missing entry. Technical interpretation and evidence quality still require a person to review them.
