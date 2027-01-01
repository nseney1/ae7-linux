# Native implementation progress

**Development checkpoint, 2027-01-01 UTC.** Use the [task register](tasks.md) for scope and the [compatibility matrix](../compatibility.md) for hardware claims. The [qualification ledger](qualification.json) retains earlier results by binary and environment. The historical source checkpoint was `e3b6c7a29b71a1d8aaf2be5e5738637c11e56a3d` with additional local files. Rebuilding that commit alone cannot reproduce the earlier or current binaries.

## Task results

| Task | Implemented and exercised | Remaining evidence or limit |
| --- | --- | --- |
| T01 | Both Python kernel checkers consume actual CLI output from the simulated card. Missing and duplicate rows, Input Source exit 0 and out-of-range Wedge Angle exit 1 are covered. | Stock Input Source has different choices. The malformed stock row remains visible. |
| T02 | Legacy behavior passed before adding the rejected `status --levels` request. Separate level rows, conversions, event handling and both real isolated traces passed. | No acoustic level can be inferred. |
| T03 | Typed multi-request plans, channel masks and complete control identities are exercised by route fixtures. | Multi-client routing on hardware needs explicit trials. |
| T04 | Each confirmation binds an individual request, settings and a fresh challenge. File replacement, changed labels and stale reviews are refused. | Live actions still need permission. Regenerate old review files. |
| T05 | The simulated mixer covers order, lock ownership, partial changes, dependency-aware reverse recovery and separate primary and cleanup errors. | Recovery after actual loss, power events or a competing writer remains conditional. |
| T06 | EQ v1, listening v2 and explicit migration have new-file, permissions, malformed-input and stale-source tests. | Preset and band readback cannot prove actual response. |
| T07 | Endpoint identity, format, negotiated precision and slot checks have fault coverage. One earlier approved stereo configuration used exact 48 kHz S16_LE with 128/512 frames. | That probe transferred no samples. No new configuration was attempted with this build. |
| T08 | Simulated S16_LE and S32_LE, stereo S24_IN32_LE material, signed extrema, fades, rate-dependent tones, partial transfers and bounded buffers passed. | Sample transport and converter precision require separate measurements. |
| T09 | Polling, per-direction clocks, fractional waits, cancellation, stalls, drain, disconnect and closure have boundary tests. | No sustained low-latency setting is qualified. |
| T10 | Synthetic markers, ambiguous echoes, clipping and calibration checks passed. Timing comparisons use the simulated device. | Real delay needs a verified attenuated loopback, calibration, repetition and load tests. |
| T11 | Headphone reference fixtures and read-only previews cover declared outlets, levels, processing and return paths. The owner identified the original 250 Ω DT 1990 PRO and Dekoni Audio Elite Velour pads. | One historical inner 3.5 mm left/right report. Confirm physical fit and condition before controlled comparisons. No response, isolation or EQ claim. |
| T12 | Typed effect trials, four purposes, renderer conflicts, stale filter or preset state, rollback and v2 previews are exercised. | See the [feature inventory](../compatibility.md#processing-and-profiles) for signal tests, bypass, DSD and proprietary gaps. |
| T13 | Capture metering and explicit recording have short-read, precise layout, destination and cleanup fixtures. | Mic priority, line, module inputs, monitor and simultaneous duplex need physical sources. Capture requires its own approval. |
| T14 | Known slots, silent peers, layout rejection and crossover transitions have speaker fixtures. | Physical 5.1, subwoofer, placement and delay unqualified. |
| T15 | Optical PCM review and IEC 61937 AC-3 inspection work on fixtures. The test-only receiver exercises split bursts and return paths in isolation. | Production encoded transfer is disabled. No approved receiver, live encoder or mirror qualification. |
| T16 | Two separate CA0132 candidates pass pinned applicability and module link checks. | No patch installed or loaded. Boot, resume and model regressions pending. The [other discrepancies](../kernel.md#filter-and-eq-follow-up) still need measurements. |
| T17 | Shared native decisions exist. | The graphical panel awaits an agreed passing CLI matrix and toolkit approval. |
| T18 | Clean builds, archive comparisons, extracted runtime, permission denial and the [disposable rehearsal](#package-rehearsal) passed. | No installation on either host distribution. |
| T19 | Independent snapshot adapter, multiple-card fixtures and read-only Mint comparison passed. | The physical input and policy remain unresolved. No UCM2 or service changes. |
| T20 | Separate component, archive, kernel and environment evidence checks reject incomplete releases. | The [qualification gaps](#qualification) block a release. |

## Inputs and offline verification

Use an ordinary account, the repository root, and an environment without `/dev/snd` for the fixture suite. Blood 0.0.29, Clang 19, ALSA 1.2.11 and the generic CPU setting were used for these development checks.

```sh
set -o pipefail
git ls-files -z --cached --modified --others --exclude-standard -- \
  'src/*' 'integration/*' 'tests/*' 'kernel/*' 'packaging/*' 'tools/*' \
  Makefile package.blood LICENSE .gitignore |
  LC_ALL=C sort -zu | xargs -0 sha256sum | sha256sum
sha256sum docs/specs/plan-for-review.md
BLOOD_JOBS=2 make
BLOOD_JOBS=2 make test lint
./build/ae7 --help
./build/ae7 --version
BLOOD_JOBS=2 make test-desktop
./build/ae7-desktop --help
./build/ae7-desktop --version
BLOOD_JOBS=2 make test-package test-desktop-package
make check-docs
sha256sum build/ae7 build/ae7-desktop
```

At `89581660756d13b62d44e5203f0d14dcf5105534` the implementation input digest was `c4d97a167b9373ec8d258633bf1b5b992c63f89bcd2e0d9b591d53b6a3e2c496`. It covers the listed paths, including packaging inputs in `packaging/`. It excludes the other guides, plans, build output and Aegis state. Check the complete archive hashes below as well. The [original plan](plan-for-review.md) still hashes to `9ed1a0231437d3f2cb646d8eec9426741e5c58fd8d59634a545ed8115af4280d`.

The [quality specification](audio-quality/README.md) adds an index supplement and validation of shared citations, requirements and task dependencies. The changed inputs to the command above are `tools/corpus.py` and `tests/test_corpus.py`. The updated input digest is `68b801b22da3690c94125b821a21f8be1e413842a4cdb5f514e71d54c4d28520`. The suite with those inputs passed 264 Python tests and three Blood tests, including one cached in the existing checkout. Blood reported zero lint findings. Both executable hashes still matched the table below. The [review record](audio-quality/review.md) distinguishes arithmetic and reference checks from the future DSP implementation.

An independent export of the 147 tracked files at `8958166` with a fresh cache ran all three Blood tests and 259 Python tests, reported zero lint findings and reproduced both executables and development archives. Those earlier tests predate the additional corpus cases. Verify the current revision with `make reproducible` and `make reproducible-desktop`. The research files, plans and index checker remain outside both distribution archives.

## Read-only diagnostics and fixture traces

Run these only in their corresponding environments. The first two and the desktop comparison used read-only access on Mint. The fixture run used simulated devices inside a separate namespace.

```sh
make isolation
make isolation-previews
set -o pipefail
pw-dump --no-colors | make isolation-desktop
make isolation-fixtures
```

Each isolated watch opened one read-only control handle and queried four endpoints. The plain invocation made 74 value reads and zero TLV reads. The levels invocation made 101 and 42. Both used 100 ms. In the regular session, removing the 32 additional level rows yielded exactly the ordinary result. The two watch snapshots matched the corresponding reports. All 22 read-only previews passed with unchanged before and after status. A different earlier build had one unexplained discrepancy, retained in the [diagnostics](../compatibility.md#read-only-diagnostics).

The adapter also used one read-only handle, 74 value reads and zero TLV reads. The separate PipeWire client supplied the graph. Desktop Line In disagreed with the Microphone selector and the output labels agreed on Speakers. Physical wiring and DSP behavior remain open. All 20 simulated preview/application trace pairs passed without exposing the host devices. None supplies live transfer evidence.

## Performance and kernel checks

The [paired runs](../performance.md#cpu-review-on-2027-01-01-utc) contain exact commands, baseline hashes, measurements and limitations. Against the immediately preceding CPU benchmark build, the ordinary marker’s whole-process CPU median fell from 29.878 to 13.5915 ms. For full periods of 24-bit program material, median peak memory fell from 18956 to 11450 KiB. All 56 simulated waveform digests matched. Compared with the much earlier review build, added checks and waits raised CPU for some streams. A pool increased CPU in both worker trials. Only the batch improved elapsed time. Keep one stream owner and retain generic code generation.

All nine [source application checks](../kernel.md#repeating-the-isolated-link-check) passed. The stock Ubuntu codec and three combinations compiled, passed MODPOST and linked with matching module name, license and vermagic. The compiler and pahole warnings remain. Kbuild skipped BTF because the matching `vmlinux` was absent. No kernel, module or firmware installation took place.

## Package rehearsal

```sh
BLOOD_JOBS=2 make reproducible
BLOOD_JOBS=2 python3 -B tests/reproducible.py --with-desktop --keep-rehearsal
```

The second command prints a new private directory. Assign that path to `rehearsal`. The reproducibility tests compare different build locations, caches, contents and modes. The current version and revision below are local development inputs. Each base executable and archive was identical across independent builds. The rehearsal revision verifies propagation of the changelog change.

| Archive | Binary SHA-256 | Archive SHA-256 |
| --- | --- | --- |
| `ae7-linux_0.1.0~dev1_amd64.deb` | `b43fba2acf845e061e8844cdfd3f47a54a9f7b5ced54c13e71534ec93a4abe4d` | `a2e9c0571288c7ceb52677732be7cf19daa9f400de77087eae664c68648bf805` |
| `ae7-linux-desktop_0.1.0~dev1_amd64.deb` | `c8788d63f92058d879aae4b4e62f8e5a17f1256332cd05177737de45fabc2b3a` | `c8b470f303d2bf0de816c65588432ffa016bd020c607cc6b0eccdd27d68a9696` |
| `ae7-linux_0.1.0~dev1+rehearsal1_amd64.deb` | `da643d173cf6057177188c068d2167eda6e559800b8ada47f206aac19986abf2` | `1fb51ea9094ffd66be7d003ed70e934f561c85aebad54b92c0c40fd2946d16e8` |
| `ae7-linux-desktop_0.1.0~dev1+rehearsal1_amd64.deb` | `a959cb1af0ac73734baa3a947284ca1c263500a413b0ca8edac80f9d955bedf7` | `83d2779d74e8ac08722202962911f708e4a3dd6cf762e267a6b4184cd9974608` |

```sh
python3 -B tests/package_runtime.py "$rehearsal/ae7-linux_0.1.0~dev1_amd64.deb"
python3 -B tests/package_lifecycle.py "$rehearsal"
python3 -B tests/package_lifecycle.py "$rehearsal" --probe-disposable
```

The extracted CLI passed help, version, missing-device, kernel permission-denial and simulated levels checks. Original archive ownership, installed paths, modes and document bytes were checked. The initial approved dpkg attempt on CLI archive `e172aefec621b17da9cdbe1aa667f1326e7cc38ab3f0d4226a9e64d7c431c0b9` stopped at unpack. A test directory reproduced EINVAL when the single-user namespace attempted to assign root ownership. The private root was discarded.

A new negative archive test caught a wrong owner. The revised test verifies root ownership on input and 47 exact private ownership overrides for the mapped ordinary account. After a fresh dry run and separate approval, `python3 -B tests/package_lifecycle.py "$rehearsal" --run-disposable` installed, upgraded and removed each component once. The CLI worked before adapter installation, with the adapter present but inactive, after explicit comparison, with the desktop unavailable, after each revision and after adapter removal. Native reports matched and synthetic state, defaults and user files stayed unchanged. The last removal left no package files. This was a private, unprivileged, offline tmpfs rehearsal. No host package operations were performed. **Do not rerun the installation without fresh approval.**

## Qualification

```sh
make qualification qualification-desktop
python3 -B tests/qualification.py cli --archive "$rehearsal/ae7-linux_0.1.0~dev1_amd64.deb" --json --require
python3 -B tests/qualification.py desktop --archive "$rehearsal/ae7-linux-desktop_0.1.0~dev1_amd64.deb" --json --require
```

Both strict commands returned 1 for the base archives. The native CLI passed 3 cells with 97 gaps. The adapter passed 1 with 57 gaps. Only Mint desktop contributes matching observations for these executables. Socket isolation, fixture and disposable records remain visible separately. A release also needs a real maintainer contact and version. No wildcard approval carries forward to hardware, system or publishing actions.

## Offline quality checkpoint

On 2027-01-01 UTC the working tree based on `d7a00784384ef3aaf0ce1d065139ca5f225c407c` added only [file analysis](../commands.md#offline-analysis) to the public grammar. The input command above at the first delivery yielded `029fc17ff23f7412d6192e4a1f78316d83b24fb2f8c20f792aa08cb61e38eb36`. Use the [verification record](audio-quality/evidence.md#current-verification) for exact commands, build and archive hashes, defects and [task boundaries](audio-quality/tasks.md). The table above records the earlier native artifacts.

The first analyzer checkpoint passed 356 Python tests and three Blood tests including one cached. Lint found nothing. The private namespace covered 20 simulated preview/application pairs and seven analyzer traces. The desktop binary stayed identical. Its package changed. Normal reports completed, with 100 gaps for the new CLI and 57 for the adapter. Both strict checks with the new archives returned 1. The schema 2 ledger remains historical. No installation, live test or release followed. Experimental meters, rendering, private file delivery and synthetic comparisons have separate fixtures only.

The later [short-vector reference and dither trials](audio-quality/peak-budget.md) exposed a 3.29 dB miss on one pattern and a crossing after ties-to-even rounding. The [duplex trial](audio-quality/evidence.md#one-period-trial) reduced accepted playback / capture from 128 / 32 to 32 / 0 on a willing boundary after SIGINT during a write. That variant costs more [CPU time](audio-quality/evidence.md#peak-and-duplex-process-costs) and remains outside production. The [new evidence pair](audio-quality/analysis-evidence-delivery.json) covers only the two rerun Q01–Q02 methods. Separate archive checks still leave the same release gaps. On those inputs 375 Python tests passed in 37 groups, with three Blood passes including one cached and no lint findings. The earlier analyzer executable and adapter bytes were unchanged. Only the compatibility matrix and dynamics guide changed in the CLI archive.

After the [second development merge](audio-quality/evidence.md#work-after-the-measurement-merge), separate tests bound a generated dry pattern to one private destination and compared the [processed bytes](audio-quality/chain.md) in memory. Only the disposable dry test can create its fixture output. Native T01–T20 gates are unchanged.

## Next milestone

Keep manual routing, physical signal and desktop policy distinct. For this listener the next hardware question is whether a known source reaches only the intended inner SB1521 3.5 mm output, with stable balance and verified return. Recheck identity, gain and levels without writing anything. Plan any new probe or playback with the owner before proceeding. Electrical and acoustic conclusions require the equipment in the [headphone protocol](../headphone-quality.md). Use the [next-session prompt](audio-quality/prompt.md) for independent band-limited reconstruction and longer final-word checks. The simulated native submission and duplex cancellation issue also remains open under Q16.
