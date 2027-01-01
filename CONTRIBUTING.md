# Contributing to ae7-linux

Start in the existing checkout. Review `git status`, `git log --oneline -5` and [the current work](docs/specs/progress.md). Read [the design](docs/design.md), [hardware and fixture guide](docs/testing.md) and [compatibility matrix](docs/compatibility.md) before proposing behavior. Preserve other contributors’ changes.

The CLI uses Blood 0.0.29 with Clang 19 and the generic CPU target, direct libasound calls and Linux HDA/CA0132. Keep shared decisions in the native core. Keep the optional adapter independent and the C boundary small. Discover cards by identity and verify the current endpoint. Never select a fixed ALSA card number.

## Run an offline change

Use the [build prerequisites](README.md#build-and-inspect) and Python 3.11 or later for the development checks. Packaging also uses dpkg, dpkg-dev and binutils. The commands below assume a trusted source tree on Linux, an ordinary account and a test environment without access to host audio. They install nothing.

```sh
make
./build/ae7 --version
./build/ae7 --help
make test
make lint
make check-docs
make test-package
make reproducible
git diff --check
```

Write a failing test through the executable or another public interface. Check the precise reason for failure. Change the smallest relevant component, run that case again and run the full suite. Use temporary files, bounded timeouts and simulated ALSA, OS or external-process boundaries for fault injection. For the optional adapter, also run `make test-desktop test-desktop-package reproducible-desktop`. Run `make isolation-fixtures` where bubblewrap, strace and user namespaces are available.

Keep development tests independent of hardware. `make isolation` and `make isolation-previews` use a real card read-only. Playback, capture, device configuration, route or gain changes, service actions and installation each require specific permission. An old review file, a passing fixture or a contributor instruction is never permission. Follow [the live procedure](docs/testing.md#live-operations).

## Keep the checkout current

| Change | Update in the same change | How to check |
| --- | --- | --- |
| Command, default, refusal or recovery | `--help`, [command reference](docs/commands.md), examples, manual in `packaging/man/`, [hardware guide](docs/testing.md), [changelog](packaging/debian/changelog) and tests | `make check-docs` and fixtures for each changed example |
| Optional adapter | [Adapter guide](integration/README.md), manual, package list, isolation and permission tests | `make test-desktop test-desktop-package` |
| Kernel or device observation | [Matrix](docs/compatibility.md), [evidence records](docs/specs/qualification.json), relevant [task](docs/specs/tasks.md) and [kernel notes](docs/kernel.md) | `make qualification qualification-desktop` and the applicable trace or hardware gate |
| Sample path, CPU or concurrency | Exact output comparisons, workload and both favorable and unfavorable results in [performance](docs/performance.md) | Matched binaries, fixtures, rates and sizes. Report wall time, total CPU, peak memory and failures separately |
| Research, measurement or review | [User guide](docs/audio/README.md), corresponding [index records](docs/corpus/README.md), limitations and affected specifications | `python3 -B tools/corpus.py check --complete` plus primary-source review |
| Package version or contents | Changelog, component manual, documented file list, explicit builder and independent archive expectations | Build twice, compare extracted contents and versions, then qualify the exact archive separately |

`make check-docs` runs as part of `make test`. It compares command bullets with the executable, checks version and option coverage, resolves local inline Markdown links and headings, verifies the corpus and displays release gaps. Keep one bullet per printed usage form. Put each signature in a single inline code span. The checker handles this repository’s Markdown conventions. It cannot establish that a description is accurate, an external URL still works or a hardware claim is justified. Inspect rendered manuals with `man -l packaging/man/ae7.1` and `man -l packaging/man/ae7-desktop.1`.

List sources due for review with an explicit UTC date and age. For example, `python3 -B tools/corpus.py review --as-of 2027-01-01 --days 180`. Open the relevant edition, check corrections and scope, and update both documents when the evidence changes. A page load alone never warrants a new evidence date. Retain earlier failed and superseded results with their artifact identities.

Agents follow [AGENTS.md](AGENTS.md). Use `aegis_scan` on intended paths before editing, split scans when needed, then use `aegis_report_outcome` for verified work. The [rule audit](docs/specs/aegis-audit.md) explains the two maintenance invariants and the limits of each check. An acknowledged report is distinct from independent verification.

## Submit a focused change

Use a feature branch for substantial work. Make a separate Conventional Commit per logical change. Stage explicit paths, inspect the staged diff and run tests before each commit or push. Direct proposed changes to `dev`. Promotion to `main`, publication of a release and installation are separate decisions. For a release, run the [artifact checks](docs/testing.md#release-evidence) with the actual candidate, all advertised routes and `--require`. An incomplete result blocks that claim.

Use the [MIT license](LICENSE) for original project work. Keep Linux changes separate in `kernel/` under the upstream license. Include provenance and redistribution terms for any third-party material. Ask before adding dependencies. Never commit generated archives, private profiles, credentials, audio or raw desktop dumps.

For a bug report, include the tested revision, distribution, kernel, ALSA version, command, expected behavior, observed behavior and whether it was a fixture, a hardware observation or an operator test. Remove paths, serials, client names and identifying data. For a sensitive report, arrange private contact with a maintainer before sharing details. Never request a live reproduction that would risk the listener or their equipment.
