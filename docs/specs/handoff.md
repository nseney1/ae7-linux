# Fresh-session handoff for ae7-linux

**Resume in the existing checkout.** Start with `git status` and `git log --oneline -5`. Preserve local changes, Aegis configuration and build evidence. Never reset or replace the checkout. The original review was on `main` at `e3b6c7a29b71a1d8aaf2be5e5738637c11e56a3d`. Most implementation files were still untracked at that checkpoint. That commit alone cannot reconstruct the working baseline. Use [implementation progress](progress.md) to reconcile later changes and locate pending hardware checks.

## Read and verify

1. Start with the two git commands below. Inspect tracked and untracked work. Read `AGENTS.md`, the [README](../../README.md), [existing architecture](../design.md) and [test guide](../testing.md). Inspect callers and existing code before each change.
2. Read the [revised plan](implementation_plan.md) and [completeness review](completeness.md). Use [the review report](review.md) for rationale, [requirements](requirements.md) for outcomes, [design](design.md) for boundaries and [tasks](tasks.md) for order. The frozen [P0](plan-for-review.md) is review history.
3. Consult [hardware evidence](../compatibility.md), [headphone research](../headphone-quality.md), [kernel notes](../kernel.md) and [packaging instructions](../../packaging/README.md). Separate proposed flags from current `--help`.
4. Follow the repository Aegis procedure. Scan all intended edits before writing. Use focused scans when the rule budget hides a relevant advisory. Report applicable returned IDs, paths, actual outcome, a unique idempotency key and test result after verification. Preserve the local config and existing rule files.

Run these checks from the repository root as the ordinary user. The Makefile selects Clang 19 and the generic CPU target.

```sh
git status
git log --oneline -5
git rev-parse HEAD
command -v blood clang-19 python3 pkg-config aegis
blood --version
clang-19 --version
pkg-config --modversion alsa
test -r /usr/include/alsa/asoundlib.h
```

To compare the 36 implementation and build inputs at review time, use Bash or Zsh. The digest excludes docs, generated build output and Aegis state. If files changed, reconcile differences before using prior results. Preserve intentional work.

```sh
set -o pipefail
git ls-files -z --cached --modified --others --exclude-standard -- \
  'src/*' 'tests/*' 'kernel/*' 'packaging/*' Makefile package.blood LICENSE .gitignore |
  sort -zu | xargs -0 sha256sum | sha256sum
sha256sum docs/specs/plan-for-review.md
```

| Checkpoint | SHA-256 |
| --- | --- |
| Implementation inputs | `d190696a934f42388bc4023bdf6d31ef8c8686e3758f78f220da6e73d409023c` |
| P0 reviewed input | `9ed1a0231437d3f2cb646d8eec9426741e5c58fd8d59634a545ed8115af4280d` |
| Local executable | `da62ed0008227a875ef2d93bd3c27a2d90441a85723268a0349ce7f13f976b79` |

## Verify a checkout

The offline suite uses device fixtures. Run it in a hardware-isolated environment. Stop on an unexpected failure. Run affected tests after each change and repeat the full suite before delivery.

```sh
make && make test && make lint && ./build/ae7 --help &&
make test-package && make reproducible && git diff --check
make test-desktop && make test-desktop-package && make reproducible-desktop
make qualification && make qualification-desktop
sha256sum build/ae7 build/ae7-desktop
```

At review time Blood 0.0.29, Clang 19.1.1 and ALSA 1.2.11 were available. The historical baseline passed 3 Blood tests including one cached, 15 CLI, 21 route, 18 PCM, 4 trace, 10 kernel checker and 2 package tests. Lint reported zero findings. Independent native builds matched. `make test-package` builds and extracts into temporary directories. `make package` creates a local development archive without installation. The current archive recipe does not ship these planning specs.

On a host with normal read access to the AE-7, these existing commands inspect the verified card without opening PCM or writing the mixer. Keep status and watch runnable without desktop access. If a sandbox has no sound devices, record that difference and continue the offline work.

```sh
./build/ae7 status
./build/ae7 status --watch 100
./build/ae7 status --levels --watch 100
make isolation
```

The [Mint observations](../compatibility.md#read-only-diagnostics) cover both status modes. A passing test never grants authority to repeat a live action. The scope of the earlier one-off probe and disposable package rehearsal ends with those operations. Preserve the owner's audio environment.

## Implementation checkpoint

Commit `93872fc` added `ae7 analyze pcm` on top of `d7a0078`. The historical fixture records identify the base plus the measured input digest. Check both before comparing them with a later build. Run `make test-analysis test-quality` with devices hidden and compare the [input and archive identities](audio-quality/evidence.md#current-verification). Keep the [peak and final-word trials](audio-quality/peak-budget.md) and the [one-period trial](audio-quality/evidence.md#one-period-trial) separate from shipping interfaces. Do not replay an earlier authorization, transfer a native result to a new artifact or expose an unqualified processing stage.

T01 and T02 protected both kernel checkers against ordinary and extended fixture output and added read-only driver dB reporting. Keep both trace checks. Use the [task register](tasks.md) for acceptance criteria, the [progress record](progress.md) for completed and open work and [the evidence matrix](../compatibility.md) for the exact tested scope. The original design and reviews describe decisions at the start of implementation.

The primary headphones were identified by the owner as the original DT 1990 PRO 250 Ω with Dekoni Audio Elite Velour pads. The inner SB1521 3.5 mm outlet has one historical left/right listening observation. Reconfirm the actual connection, pads and level before any future comparison. Unknown wear, seal, gain and acoustic response prevent an equipment-specific recommendation.

Read [the contribution guide](../../CONTRIBUTING.md) and [Aegis audit](aegis-audit.md) before editing. Check the [offline results](audio-quality/evidence.md), [quality plan](audio-quality/implementation_plan.md) and [copyable prompt](audio-quality/prompt.md) independently of the current hardware gates. The command reference and audio guide ship with the CLI. The [indexed research](../corpus/README.md), specifications, qualification inputs and test tools stay in the repository.

## Paste-ready prompt

```text
Continue ae7-linux in the existing checkout. Begin with git status and git log --oneline -5. Preserve the tree, existing rules and device state. Read AGENTS.md, README.md, docs/design.md, docs/testing.md and docs/specs/handoff.md. Follow the reading order there and reconcile docs/specs/progress.md with the actual revision and pending tests. Verify Blood 0.0.29, Clang 19, ALSA and the offline baseline. Use Aegis before edits and report verified outcomes afterward. Write failing public behavioral tests first. Keep the shared Blood core and direct libasound FFI independent of services. Respect unfinished T01–T20 hardware gates. Read docs/specs/audio-quality/prompt.md for the next research-backed work. Previous live approvals are spent. Ask before opening PCM, changing mixers, raising gain, playing, recording, interrupting services, installing, adding dependencies, modifying a system, firmware or kernel, publishing, or adding rules. Keep evidence, compatibility and both documentation sets current. Report exact commands, measured changes, limitations and remaining approvals.
```
