# Offline quality verification

**2027-01-01 UTC, development tree.** The [task register](tasks.md) separates the public file analyzer, disposable research fixtures and blocked hardware and release gates. The results below use generated inputs. No device permission, media, reference recordings, new dependency, service, installation, publication or change in licensing was required.

## Work after the first merge

[Pull request 5](https://github.com/nseney1/ae7-linux/pull/5) merged the measured [worker](batches.md), [snapshot](snapshot.md) and [dry confirmation](dry-review.md) comparisons into development revision `c9dcd79f304a5e29e5bf0741bc9a20e6d93a02e8`. The staged tree at `5f5be60` passed 490 Python and three Blood tests in 569.94 seconds, with zero lint findings, the adapter and both archive suites. The clocks and expiry build at `a335263` had passed 489 Python and three Blood tests in 599.77 seconds. A further review identified three cost tables missing their data rows. A new documentation test first accepted an empty table. After adding the check, the first guide failure was in the speaker results. Recomputing all 31 rows from the original individual pairs restored all three tables. The merged tree matched the tested tree. No hosted checks were reported.

The [complete stereo grid](analysis-grid.md) independently compared 26 files and 52 channel energies, including every final partial chunk at every supported rate and source width. Both working-tree runs produced the same numerical report. The measure and check commands stay in the checkout. The shipping summary is unchanged.

The [ten-second ideal-sinc comparison](ideal.md) produced a 12.145832 dB difference from the finite estimate at 96 kHz. At every rate both ideal intervals enclosed the independent maximum for the generated mirror. The first windowed result missed the short reference, the checker initially lacked exact binary coefficients and the finite meter initially refused 441000 frames. Extending its disposable summary left the public analyzer unchanged.

The [file spectrum comparison](file-spectrum.md) based on `7e9afea` first rejected a signed file on the named generator. The serial implementation passed 72 comparisons. With radix-2 the 144 checks and a ten-second run passed. Of 660 measured pairs, 330 compared direct and radix-2 transforms. All but the one-window workload met the local criteria in that comparison. Detailed bins and tone estimates remain outside file analysis.

The [full-convolution trial](convolution.md) first rejected both longer requests. The two disposable methods now agree with the integer reference through the last sample for a ten-second input and 512-frame tail. A direct comparison on `7e9afea` justified trying a transform. Among the 11 matched workloads on `e03ba82`, only four met all the local cost criteria. No automatic selection or processed output follows.

The [blind echo trials](overlap.md) based on `e03ba82` compared 120 held-out synthetic results across three policies. The blind decision failed 24 of 40 cases. The first multi-case timing check caught a leftover memory profile. Isolating the workloads restored the interruption checks before collecting 660 measured pairs. This does not establish speech quality or authorize recording.

After adding that suite, a non-shipping receiver rebuild on `74b4f8b` differed even after accounting for its temporary paths and build ID. The earlier fixture SHA-256 was `62283712f2378430ca76952a7b637036e13bfd49b49070c55442f690421428a6`, the new one `3c6d61480ac925b1ad4552cbc7546098f501d2702d10bf2b0c664da02b5116e8`. The 28 remaining bytes were 14 DWARF `DW_AT_name` references, verified with `readelf --debug-dump=info --wide`. Both offsets, 27210 and 31, resolve to the same name `q`. The latter is also a suffix of the temporary directory in the new debug string table. No other bytes differed after those diagnostic comparisons. Retain both originals. Neither qualifies for byte-identical reproduction. The CLI, adapter and three preloaded fixtures matched their saved bytes exactly.

The [expiry comparison](dry-review.md#expiry-while-rechecking-files) based on `e03ba82` first missed an expiry during a configured file check. The original linked fixture continued to read 32768 bytes, eight more bytes and a 222-byte plan after expiry on the first chunk. The guarded trial removed later chunk and plan accesses across 22 expiry and 22 interruption points. All 19 authority tests passed. The extra checks cost 236 polls at maximum length and missed CPU limits on two of nine workloads in 270 pairs. Neither fixture establishes a live setup deadline. The [staged convolution](convolution.md) change at `d6473e0` passed 544 Python tests, three Blood tests, lint, adapter, both package suites and the joint scope check in 1189.17 seconds.

The first five commits through `a0bd9a4f811d13388c345455ebdb90f2bdc6bbd2` reached `dev` as `b2645097ba73c879409cd93da4cc5b3a53e2140e` in [pull request 1](https://github.com/nseney1/ae7-linux/pull/1). Their tree IDs matched. On 2027-01-01 UTC, work on `feature/offline-reconstruction` started there with seven generated inputs copied byte-for-byte to `build/pre-reconstruction-e114114f-b598-4aab-b78e-6e6b374b1eb4/` using non-source suffixes. The [continuous reconstruction follow-up](band-model.md) and [duplex service measurements](duplex.md) report their own first failures, controls and machine limits. These checks leave the public schema and live behavior intact. Earlier evidence below retains its original identities.

### Follow-up verification

* [Block-copy costs](snapshot.md#copying-validated-blocks) on a working tree based on `7567e20` covered 540 successful and 240 refused pairs. The 24-bit preview added 6.2265 ms median paired CPU and maximum 24-bit analysis added 5.9300 ms. Ten successful and five refused workloads missed at least one condition. The unchanged CLI remains the reference.
* [Signed range and raw marker order](snapshot.md#signed-24-bit-range-and-carrier-order) based on `c2af919` preserved the original refusal precedence in 48 mixed-error cases. Both target CPU intervals missed their limits. Of 26 workloads, 13 missed a cost check in 780 pairs. Retain the original reader.
* [Heap and observer study](allocations.md) based on `74b4f8b` used `BLOOD_JOBS=2 python3 -B tests/analysis_memory.py --runs 30`. The missing runner and later acceptance of a changed profile target both failed first. The two grids of 780 measured pairs passed all output and cancellation checks. The highest observed Blood heap peak was 7,713,120 bytes. Observer comparisons exceeded at least one limit in 21 cases. These are tracked and host-specific observations.
* [Buffer reuse](reuse.md) based on `d6473e0` initially lacked the `--reuse` option and later accepted changed site attribution. The corrected run checked the sites before 780 measured pairs. The trial lowered cumulative allocation by 7,649,104 bytes on the longest wide inputs and left the live peak unchanged. Eleven workloads missed limits, so the CLI keeps its current reader.
* [Converter limits](response.md) based on `af897f1` first failed on the new grid request. Seven response tests and 360 measured pairs checked 12 rate changes. The conditional response bounds passed for the ordinary filters. A −82.83076 dB stopband peak between the earlier probes failed as intended. The largest median CPU increase to check a grid was 114.1315 ms. The command set remains unchanged.
* [Linked builds](fixture-builds.md) based on `879044f` first differed across roots. With the same internal path in separate private namespaces each of five executable pairs matched with debug data intact. Across 1050 measured pairs the one-period trial raised CPU and both session p99 costs at all four rates. The expiry checks missed three CPU limits. Ordinary debug output can still vary with paths.
* [Seeking and loss](seek.md) based on `99caf94` first accepted undeclared concealment. Twelve container and two optional external checks passed. Against each uninterrupted decode, 60 FLAC seeks matched and 40 direct Opus seeks differed. Eighty milliseconds of extra requested history did not resolve any case starting after zero. All 24 loss trials changed other frames too. The 330 process pairs are external measurements only.
* [Trace replay and isolation](analysis-grid.md#isolated-reads-and-output-failure) based on `879044f` first accepted output before closing the cancellation descriptor and a trace missing every cancellation check. Nine replay tests and 35 isolated runs now cover order, masks, lengths, exact summaries and refusals. Separate regular-file limits checked output ending one byte short. The four exact energy examples now retain all digits of the original reports.
* [Partial reads](retries.md) based on `6b6d1e6` first continued from offset three after expiry. The new linked variant avoided all 27 extra calls across 18 injected stops. Both variants preserved the bytes in nine successful split cases each. The 22 authority tests passed. The first 270 ordinary transfer pairs exceeded CPU limits on both long wide inputs. The 1320-pair repeat with six reproducible test programs retained a CPU miss on cancellation during configuration for the retry trial. Three duplex data turns exceeded one nominal period in elapsed time.
* [Quiet filter tails](decay.md) first failed with an invalid trial. A 512-frame impulse exposed nonzero state despite zero energy in both channels. All 58 checks against independent integer rounding passed, including the smallest positive binary64 value in the nearly cancelling case. The 300 measured pairs on `151d89d` covered ten inputs, verification and repeated filtering. No processor setting, playback path or shipped summary changed.

* The first staged [reconstruction](band-model.md) check failed `Package.test_package` because a guide linked to an unpackaged specification. Installed guides now refer to installed pages, with source-only paths shown separately. Both five-test package suites passed. The complete staged retry for `619faf3` passed 389 Python and three Blood tests, zero lint findings, in 246.82 seconds.
* The [duplex check](duplex.md) for `033aa2b` passed 394 Python and three Blood tests, zero lint findings, in 288.76 seconds. Both checks used separate temporary exports of the exact staged files and covered the adapter and both archive suites. No installation was performed.
* The [native cost study](native-cost.md) compares the accepted CLI with its predecessor and two disposable builds. The 24-bit preview regression persisted. Neither substitution met the stated criteria. No timing threshold was added to CI.
* The [codec run](codec.md) records the external tool, metadata checks, first failure, per-rate measurements, tandem error and CPU on 2027-01-01 UTC. Four losses of precision and four deliberately dropped pages failed comparison. The project adds no decoder dependency.
* The staged native-cost and codec commits `eb9466e` and `c05e7db` passed 398 and 402 Python tests in 366.49 and 331.66 seconds respectively, each with three Blood tests, zero lint findings, both components and both package suites. The [meter comparison](meter-comparison.md) gives the next serial results, including the differences in the transition band.

## Work after the measurement merge

[Pull request 2](https://github.com/nseney1/ae7-linux/pull/2) merged `a748db9c1383fa0a9c90bc66fbeb2eb421218541` into `dev` at `470825d1bda1827bdf31ca25f1d229cacdef69ec` on 2027-01-01 UTC. Both trees were `7848a33b0065a38b451f6693e54cd8a68b5269f2`. The staged suite passed 412 Python and three Blood tests with zero lint findings in 299.98 seconds. The first corpus check rejected an unregistered ITU index citation. After indexing the status page, all 89 topics and 85 sources passed. GitHub listed no hosted checks.

The [private dry experiment](private-delivery.md) connects Q06 to the test-only Q10 sink. Both the one-frame preview failure and the missing filesystem fault cases are recorded with the final 22 export tests. The generated pattern cannot be replaced with personal material. No processed output is eligible for this file test.

The staged dry experiment at `1d97d40` passed 420 Python and three Blood tests with zero lint findings in 279.90 seconds. The [combined reference](chain.md) adds an in-memory comparison of the final bytes and peaks with independent calculations. Its 180 measured pairs include a dry control in the same executable. Both comparison modes initially failed to stop while blocked on reference input.

The staged combined reference at `347c948` passed 427 Python and three Blood tests with zero lint findings in 446.04 seconds. The [lookahead comparison](lookahead.md) then checked four ways to compute an inclusive maximum with 540 matched pairs. It exposed a 480-comparison update in the deque and retained a slow elapsed outlier in the block variant. These fixtures change no gain.

The staged lookahead check at `06eb527` passed 433 Python and three Blood tests with zero lint findings in 302.38 seconds. The [next 300 pairs](targets.md) cover integrated readings before and after rounding, two final samples outside the meter window and the cost of denser nonlinear sampling. The original alias, unavailable reading and interruption failures remain in the note. All of these methods are confined to separate test executables.

## Work after the rendering merge

[Pull request 3](https://github.com/nseney1/ae7-linux/pull/3) merged `ef3618e258e8e7f4e91b2d234e7ea332327690c6` into `dev` at `a3e6c003151e7fdfbae2f104501963b4022d3e5f` on 2027-01-01 UTC. Both trees were `a2e887cd4e70c0185a7a4d2e4ccd4d431be676a0`. The staged verification passed 442 Python and three Blood tests with zero lint findings in 300.08 seconds. GitHub listed no hosted checks.

The [seating study](seating.md) compares two fitted FIRs with dry synthetic data on unseen placements. Both the original 300-pair run and the follow-up after adding absolute peak flags are recorded. The case with a worse single ear and the case with a lower overall peak both failed the intended per-channel gates. Neither result describes the owner's actual equipment.

The staged tree for `554b987` passed 451 Python and three Blood tests with zero lint findings, adapter and both package suites in 285.37 seconds. The [six-channel and spatial follow-up](bass.md) adds 270 measured pairs. Two split cases overloaded and opposite ear signals canceled in mono. No physical return has been measured.

The staged check for `08d7f68` passed 457 Python and three Blood tests with zero lint findings, adapter and both package suites in 291.17 seconds. The [adaptive echo experiment](echo.md) adds two 300-pair comparisons, the blocked-summary failure and the revised damage measures. Updating through overlap changed wanted content. A clipped signal could show higher residual error after subtraction. No speech or microphone measurement follows.

## Work after the validation merge

[Pull request 4](https://github.com/nseney1/ae7-linux/pull/4) merged `50563806da77258f90ce48ab7e534bb1534bc3bd` into `dev` at `d1e6494044e32c27b1e5058b50d4f9b7d1de5e4c` on 2027-01-01 UTC. Both trees were `d0eee621588d39f823ac66dd561c5fe629ce931d`. The staged verification passed 463 Python and three Blood tests with zero lint findings in 273.19 seconds. GitHub listed no hosted checks.

The [bounded marker comparison](batches.md) covered 360 measured pairs, exact order, fallback, guard checks and aggregate CPU. The outer sandbox refused process tracing. A device-free private namespace showed additional runtime threads even with a small active job count. Neither worker limit met the cost gates.

At `5e4b930` the worker changes passed 469 Python and three Blood tests, zero lint findings, the adapter and both package suites in 313.31 seconds. The [snapshot study](snapshot.md) records 3720 pairs, including a repeat on 18 workloads and failures at opposite ends of the same ten-second file. Both reader candidates stay outside the product.

The staged reader comparison at `0abf619` passed 473 Python tests and three Blood tests, zero lint findings, the adapter and both package suites in 342.27 seconds. The next [dry plan trial](dry-review.md) checks authorization and recovery through linked fixtures. The first changed plan was accepted. Both early and late changes now stop the trial, with separate comparisons of startup and delivery costs. The dry plan at `d4ac0ec` passed 484 Python and three Blood tests including the adapter and both package suites with zero lint findings in 388.11 seconds. A further [challenge and expiry test](dry-review.md#fresh-confirmation) records the earlier static reply and privacy failures, guard timing and exact accepted prefixes.

## Offline analysis

The checkout was clean on `main` at `d7a00784384ef3aaf0ce1d065139ca5f225c407c`. Work continued locally on `feature/offline-audio-quality` at that base. The [progress digest command](../progress.md#inputs-and-offline-verification) gave `68b801b22da3690c94125b821a21f8be1e413842a4cdb5f514e71d54c4d28520` before edits and `0dde77b411b8abef5d2790a99b9aed16b189abb720d215f135ee45c24afdc879` at the first offline checkpoint. It includes untracked implementation inputs. Other guides and local Aegis configuration are outside its scope. The narrower [review-time command](../handoff.md#read-and-verify) gave `d27cdd0588c31045269bc61bb4895a553c8f21bb4a335e5d63ea2937eb89f4a2` before edits. The original P0 still hashes to `9ed1a0231437d3f2cb646d8eec9426741e5c58fd8d59634a545ed8115af4280d`. The review at `e3b6c7a` depended on additional files. The implemented native checkpoint was `8958166` with later corpus changes in `tools/corpus.py` and `tests/test_corpus.py`.

The ordinary account had uid 1000 and no `/dev/snd`. Linux x86-64, kernel `7.0.0-56-generic`, Blood 0.0.29, Clang 19.1.1, generic CPU, ALSA 1.2.11 with headers and Python 3.12.3 matched the development prerequisites. Blood used temporary cache storage when the home cache was read-only. Existing ignored build inputs were preserved separately under `build/pre-q01-pM3oZOHh/`. A second copy of the generated Blood version function there first caused a duplicate definition. Giving that backup a non-source suffix preserved its contents and restored the original build.

### Current verification

Follow [the later development work](#work-after-the-first-merge) for the added fixtures and costs. Those changes leave the installed executable code unchanged. Documentation in the CLI package has changed since the [first delivery](#first-delivery-verification). Compare the archive hash of the actual build before drawing a package conclusion.

### First delivery verification

The first delivery input digest was `029fc17ff23f7412d6192e4a1f78316d83b24fb2f8c20f792aa08cb61e38eb36` using the [progress command](../progress.md#inputs-and-offline-verification) with the same base revision and toolchain. The only public extension remains Q01–Q02. For Q03, Q09 and Q10 see [the measured counterexample and output failure history](peak-budget.md). Q16 remains blocked in the [native control](#one-period-trial). The [paired benchmark](#peak-and-duplex-process-costs) includes the cost of the extra checks. The shipping executables and hardware permissions are unchanged.

The first rerun at inputs `0dde77b411b8abef5d2790a99b9aed16b189abb720d215f135ee45c24afdc879` passed 356 Python tests and three Blood tests. Seven earlier generated inputs and outputs remain under `build/pre-period-YHdQtcSo/` with non-source suffixes. The next run, `build/quality-suite-rSsS7ob3`, passed 373 Python tests, but the later export close tests were introduced after its export group. The full rerun on the final inputs, `build/quality-suite-LtrV127Z`, passed 375 Python tests in 37 groups, including nine desktop tests and five for each package. Three Blood tests passed, one cached. Lint reported zero findings. The final documentation check covered 21 CLI and three desktop signatures, 559 links, 88 topics and 82 sources. The quality search returned 13 topics. Both kernel checker consumers retained the expected results with and without levels. Layer 1 reported 41/41 passed with 40 unverified, including missing syntax drivers. The read-only Git directory prevented ambient telemetry. Aegis outcome claims are separate from verification and permission.

The [intermediate pair](analysis-evidence-peak.json) binds `6f1b263a32d7911c819f5aab41a814ac755c620fafcd2cceb3d67a702980e2e8` at 2027-01-01T03:13:05Z. After the two cleanup regressions the [new pair](analysis-evidence-delivery.json) records the rerun at 2027-01-01T03:18:33Z. Both are separate fixture records. Supplying the latest digest and archive with any of the three earlier sets returns 1 with stale rows 1 and 2. The latest returns 0 with `offline_complete=true` and `release=false`. The existing native ledger was left intact.

Use the [full command sequence](#reproduction-and-artifacts) below. A new rehearsal generates a different private directory name. This run used `build/rehearsal-6pb1wo6z`. Change that directory in the commands when repeating the experiment. Each strict command is independent and is expected to exit 1 while the matrix has gaps.

```sh
export BLOOD_JOBS=2
python3 -B tests/analysis.py -v Analysis.test_two_silent_frames ExactEnergy.test_limbs
python3 -B tests/cli.py -v Hardware.test_kernel_consumers Hardware.test_levels Hardware.test_driver_scales
make test-quality
python3 -B tests/quality_evidence.py build/ae7 build/rehearsal-6pb1wo6z/ae7-linux_0.1.0~dev1_amd64.deb d7a00784384ef3aaf0ce1d065139ca5f225c407c 029fc17ff23f7412d6192e4a1f78316d83b24fb2f8c20f792aa08cb61e38eb36 <docs/specs/audio-quality/analysis-evidence-delivery.json
r=build/rehearsal-6pb1wo6z
sha256sum "$r"/*.deb
python3 -B tests/package_lifecycle.py "$r"
python3 -B tests/package_runtime.py "$r/ae7-linux_0.1.0~dev1_amd64.deb"
python3 -B tests/qualification.py cli --archive "$r/ae7-linux_0.1.0~dev1_amd64.deb" --json --require
python3 -B tests/qualification.py desktop --archive "$r/ae7-linux-desktop_0.1.0~dev1_amd64.deb" --json --require
```

| Component | Executable SHA-256 | Archive SHA-256 | Matched / missing |
| --- | --- | --- | ---: |
| CLI | `716196a7942e0a3c1c3ece664708ddb3ff7d3e0522abfd1ffe527095b430cce8` | `8f28e70d89c57f987c6808730f45899c08cad81a7f2db73f804f2558a20f1778` | 0 / 100 |
| Adapter | `c8788d63f92058d879aae4b4e62f8e5a17f1256332cd05177737de45fabc2b3a` | `08e760aec76209e13b099bffd4143598124cbd9746d6b1d9a07ec6c9989e081e` | 1 / 57 |

Both ordinary archive reports without `--require` returned 0 and `complete=false`. The CLI report also had 22 unmatched or nonpassing records and the adapter 21. Independent builds matched both component pairs, including 39 and 20 extracted entries respectively. Comparing the previous rehearsal with this one initially failed because the temporary destination lacked a parent directory. After creating it, the CLI archive differed only in the packaged compatibility and dynamics guides. The adapter was unchanged. The extracted eight-byte test passed with no stderr, as did both help and version comparisons. The base and revised archives passed lifecycle inspection only. Private namespaces again needed permission after NETLINK_ROUTE was denied. In isolation the minimal extracted CLI passed and the fixtures exercised 20 simulated transfer pairs plus seven no-device analysis traces. No installation or device access took place.

### First public regression

Run from the root in an isolated ordinary account.

```sh
test ! -e /dev/snd && python3 -B tests/analysis.py -v Analysis.test_two_silent_frames
```

Before changing dispatch, the real CLI `b43fba2acf845e061e8844cdfd3f47a54a9f7b5ced54c13e71534ec93a4abe4d` returned 1 on `ae7 analyze pcm FILE 48000 S16_LE 2`. Stdout was empty, stderr had 3429 bytes beginning with `ae7: usage: ae7 status`. There was no analysis branch. The first extracted-package check also failed. The same test and [standalone check](tasks.md#first-delivery) now succeed from a separate working directory with a temporary file containing exactly eight zero bytes. Each ordered channel reports two zeros, zero signed endpoint counts and peak, silence and two null dB fields. No path, extra fields, file changes or secondary output. The [v1 contract](design.md#offline-analysis) is unchanged.

[Dispatch](../../../src/main.blood) precedes all live flags and discovery. The [snapshot reader](../../../src/samples.blood) validates canonical fields, regular file, exact size, identity, alignment and carrier markers. It checks cancellation between chunks of at most 4096 frames. File stability during reads is an operator condition. Metadata checks cannot prove immutability on hostile storage. A chance match on a carrier marker also refuses the input.

[The serial pass](../../../src/analysis.blood) restores signed 24-bit source units after validating divisibility by 256. Per-channel maximum S32 energy is 4427218577690292387840000, requiring 82 bits. The two sums of high and low words need at most 50 and 52 bits respectively. The exact integer sums survive until recombination for the logarithm. [Public tests](../../../tests/analysis.py) use Python integers and 60-digit Decimal references within 0.000001 dB. Silent channels have no logarithm. One change from 2³⁰ to 2³⁰−1 among 960000 samples changes energy by 2147483647 yet changes RMS by only −8.42642 × 10⁻¹⁵ dB. The separate [synthetic executable](../../../tests/energy.blood.in) checks three base-2³² limbs in low-first order against Python, then reconstructs each channel sum. The shipping CLI rejects that request.

The checks include both rails, channel order, one silent side, full length, final partial chunks, wrong signs, changed paths and descriptors, EINTR, short reads, premature EOF, EIO, close failure, interruption and a failing output sink. Initial test diagnostics assumed enum names and a disposable Blood build used unsupported string addition. The observed error strings and Blood interpolation corrected those test failures. Independent review of `2a64f894` found two further defects. An invalid UTF-8 filename selected a different, silent file via replacement decoding. A full pipe timed out after SIGINT during output. Original filename bytes are now checked before lookup, literal U+FFFD remains valid and the previous mask is restored before output. The closed-pipe case and `/dev/full` return 1 with `ae7: output failed`. Consumers must require both a complete line and successful exit.

### Reproduction and artifacts

The following figures describe the first analyzer build. For later inputs use [the first delivery record](#first-delivery-verification) and its archive directory.

The first offline checkpoint passed 356 Python tests across 35 invocations, including 92 analyzer and quality tests, nine desktop tests and five tests for each package. Blood reported three passes, one cached, and zero lint findings. Its documentation checks covered 21 CLI and three adapter signatures and 519 links. The complete corpus has 88 topics and 82 sources. The analyzer and experimental groups are included in `make test`. Local log `build/quality-suite-8Tpl641J` follows the earlier 354-test run `build/quality-suite-HmN3kJvl` before the two multi-seed cases. A prior run stopped during the adapter check because a new documentation link preceded its target. Once the page existed, both link checks and the complete reruns passed.

Scans used the rule IDs returned for each path with no mandatory omission. Outcome receipts grant no approval. The supplemental Layer 1 hook reported 40/40 passed with 39 unverified, including warnings about missing syntax drivers and excluded tests. The sandbox blocked ambient telemetry in the read-only Git directory. The hook cannot substitute for runtime or manual review.

The baseline ran the [native sequence](../progress.md#inputs-and-offline-verification), both real checker subprocesses on fixture status, both independent builds and normal qualification. It reproduced the earlier archive and executable hashes, 264 Python tests, three Blood passes including one cached and zero lint findings. Both ordinary and level-enabled output gave Input Source 0, Wedge Angle 1 on the fixture's out-of-range observation, and 2 for missing or duplicate rows. Raw values remain visible.

```sh
set -e -o pipefail
test "$(id -u)" -ne 0
test ! -e /dev/snd
export BLOOD_JOBS=2
python3 -B tools/corpus.py check --complete
python3 -B tools/corpus.py search quality-
make
make test-analysis
python3 -B tests/cli.py -v Hardware.test_kernel_consumers Hardware.test_levels Hardware.test_driver_scales
make test lint
./build/ae7 --help
./build/ae7 --version
make test-desktop
./build/ae7-desktop --help
./build/ae7-desktop --version
make test-package test-desktop-package
make check-docs qualification qualification-desktop
make isolation-fixtures
make reproducible
make reproducible-desktop
python3 -B tests/reproducible.py --with-desktop --keep-rehearsal
sha256sum build/ae7 build/ae7-desktop
git diff --check
```

Use the freshly printed rehearsal directory when repeating the following commands. This run used `build/rehearsal-1xugvyqu`. The default lifecycle command inspects only. The runtime check extracts into a temporary directory. No package was installed.

```sh
r=build/rehearsal-1xugvyqu
sha256sum "$r"/*.deb
python3 -B tests/package_lifecycle.py "$r"
python3 -B tests/package_runtime.py "$r/ae7-linux_0.1.0~dev1_amd64.deb"
```

| Component 0.1.0~dev1 | Executable SHA-256 | Archive SHA-256 | Extracted entries |
| --- | --- | --- | ---: |
| CLI | `716196a7942e0a3c1c3ece664708ddb3ff7d3e0522abfd1ffe527095b430cce8` | `e9d6c5acd6fbbf13216b2017ec998f83a8c475f4aed8aeafa9930e6781b18972` | 39 |
| Adapter | `c8788d63f92058d879aae4b4e62f8e5a17f1256332cd05177737de45fabc2b3a` | `08e760aec76209e13b099bffd4143598124cbd9746d6b1d9a07ec6c9989e081e` | 20 |

Fresh cache roots and different source paths gave identical binaries, archive bytes, extracted paths, modes and contents per component. The CLI also built without adapter sources. A local version change propagated to both components. Archive inspection covered the base and `+rehearsal1` variants. Neither archive includes experimental interfaces. A separate extraction reproduced the eight-byte silence summary, help and version with an empty environment. The minimal extracted CLI passed identity, no-card, EACCES and simulated levels checks. In the outer sandbox bubblewrap could not create its NETLINK_ROUTE socket. The private namespace runs succeeded with permission to set up that namespace. [Analyzer traces](../../../tests/analysis_trace.py) covered silence and six invalid inputs. They admitted only expected loading, input, cancellation, output and exit behavior. No device or service call, side file or subprocess occurred in those traces. All 20 separate simulated transfer preview/application pairs passed. These checks do not certify the live environment.

## Evidence boundaries

The [joint comparison](distribution.md) applies these pins and the full grid to both development artifacts and the native inventory. Its positive control synthesizes a complete native matrix in a temporary directory. The negative controls include losing a final observation, changing one energy unit and dropping an optional route. A passing control covers the accounting only. The original [ledger](../qualification.json) remains incomplete.

On 2027-01-01 UTC the [fixture checker](measurement.md#proposed-evidence-format) first returned 0 for both a symlink and a reversed timestamp. It returned 2 on a clean build and omitted the full list of failed IDs. Four assertions failed and one expected report field was absent. After correction, `python3 -B tests/quality_evidence_tests.py -f` passed 11 tests and `python3 -B tests/qualification_tests.py` passed eight. Stale observations no longer supply missing methods. The checked-in initial and second pairs against the `1xugvyqu` rehearsal and the peak and delivery pairs against the `6pb1wo6z` rehearsal returned 0 on their original working-tree pins. Appending `--clean` for each returned 1 with both rows stale and both methods missing. This is a consistency test against saved artifacts. The runs were not made on a clean tree and no native record changed. A twelfth evidence test exposed buffered output failure on `/dev/full` with exit 120 and a Python shutdown message. Explicit output now fails with exit 2 and `offline report failed`. All 12 tests passed.

[Two earlier fixture records](analysis-evidence.json) bind the silence test and the full-length S32 energy comparison to that checkpoint’s dirty source digest and exact CLI artifacts. The energy protocol runs a disposable executable compiled from the same accumulator. The listed binary identifies the shipping build under comparison. The artifact hashes do not prove that the test ran. The [checker](../../../tests/quality_evidence.py) accepts two known methods only and checks the independent pins supplied by the caller. Compare the working digest first. Its initial stale-binary negative control incorrectly returned 0. The [negative tests](../../../tests/quality_evidence_tests.py) now cover changed artifacts, missing methods, conflicts, withdrawal, private canaries and malformed records. Nonpassing history blocks completion, even with a subsequent pass. This subset never approves a release.

```sh
BLOOD_JOBS=2 python3 -B tests/analysis.py -v Analysis.test_two_silent_frames ExactEnergy.test_limbs
python3 -B tests/quality_evidence.py build/ae7 build/rehearsal-1xugvyqu/ae7-linux_0.1.0~dev1_amd64.deb d7a00784384ef3aaf0ce1d065139ca5f225c407c 0dde77b411b8abef5d2790a99b9aed16b189abb720d215f135ee45c24afdc879 <docs/specs/audio-quality/analysis-evidence.json
```

The fixture check returned 0 with two passes, no stale pins and `release=false`. The later [stereo check](distribution.md) joins this evidence class to the native inventory for a clean build. General method selection, independent resolution of prior failures and a complete [release decision](measurement.md#distribution) remain pending. The existing schema 2 ledger retains its original evidence. The [prior run](analysis-evidence-initial.json) binds inputs `726fb4c1692488eca0a843973a1d0786d45353338d52159796aa2d9cd75603a7`, before the test-only dither extension. Checking those two records with the then-current digest returned 1 and identified both as stale. Repeating the two methods against those inputs produced the separate second record. The executable bytes did not change.

Each strict command below returned 1, as expected. Run separately. The normal report is informational and returns 0 even when incomplete. With the named archives the CLI has 0 matched and 100 missing cells, the adapter 1 matched and 57 missing. The adapter binary is unchanged but both archives changed. No prior approval transfers.

```sh
python3 -B tests/qualification.py cli --archive build/rehearsal-1xugvyqu/ae7-linux_0.1.0~dev1_amd64.deb --json --require
python3 -B tests/qualification.py desktop --archive build/rehearsal-1xugvyqu/ae7-linux-desktop_0.1.0~dev1_amd64.deb --json --require
```

## Source checks

The [dated inventory](research.md) and [user guides](../../audio/README.md) supply background. Only local, original mathematical and synthetic work was included. The [MIT license](../../../LICENSE) continues to govern original work and [kernel terms](../../kernel.md) remain separate.

Checked 2027-01-01 UTC. The numerical references and their scope are as follows.

* The [Oracle arithmetic chapter](https://docs.oracle.com/cd/E19957-01/806-3568/ncg_math.html) and [NVIDIA examples](https://docs.nvidia.com/cuda/floating-point/index.html) discuss earlier IEEE editions. They motivate separating integer accumulation from floating-point display. The local compiler reports radix 2 and 24 and 53 significand bits. The integer oracle and numerical tests supply the implementation evidence.
* The [ITU-R index](https://www.itu.int/rec/R-REC-BS.1770/en) lists BS.1770-6, December 2026, in force. No subsequent correction was listed there. Use Annex 1 including the high-rate guidance and Annex 2 for the respective methods. [BS.2217-2](https://www.itu.int/pub/R-REP-BS.2217) supersedes the earlier report. The project interpolation filter has separate measurements.
* [EBU Tech 3341](https://tech.ebu.ch/docs/tech/tech3341.pdf) and [Tech 3342](https://tech.ebu.ch/docs/tech/tech3342.pdf), November 2023 v4, distinguish metering and range. The experiment uses strict integrated gates at −70 LKFS and 10 LU below the retained mean power level. Range uses inclusive gates at −70 LUFS and 20 LU below its retained mean, nearest indices to 10% and 95% of n−1. Ambiguous filtered thresholds return unresolved. The range trial omits the suggested 1.5 s of trailing silence and is shorter than the first minute of unstable range readings. The [EBU sequence terms](https://tech.ebu.ch/files/live/sites/tech/files/shared/testmaterial/use%20of%20EBU%20AUDIO%20test%20sequences.pdf) restrict use to internal noncommercial R&D and restrict copying, modification and distribution. No test set was fetched.
* The [W3C Audio EQ Cookbook](https://www.w3.org/TR/audio-eq-cookbook/) is a June 2021 Note. The relevant equations agreed with the [editor’s copy](https://webaudio.github.io/Audio-EQ-Cookbook/audio-eq-cookbook.html). Some issue bodies were unavailable. The implementation checks a single fixed cut independently.
* [FLAC RFC 9639](https://www.rfc-editor.org/rfc/rfc9639.html) has [verified errata 8256 and 8810](https://www.rfc-editor.org/rfc/inline-errata/rfc9639.html). [Opus RFC 6716](https://www.rfc-editor.org/rfc/rfc6716.html) has [erratum 4853](https://www.rfc-editor.org/rfc/inline-errata/rfc6716.html) and [decoder updates](https://www.rfc-editor.org/rfc/rfc8251.html). [Ogg Opus](https://www.rfc-editor.org/rfc/rfc7845.html) distinguishes pre-skip and output gain, with [additional mappings](https://www.rfc-editor.org/rfc/rfc8486.html). The inline errata views identify corrections only. No codec source or vectors were imported. An implementation, its rights and its conformance would each need separate review.

## Experimental results

Run `BLOOD_JOBS=2 make test-quality` for the following disposable tests. Each linked Python file is also runnable with `python3 -B` after building the fixture prerequisites. [The builder](../../../tests/quality_build.py) stages Blood entry points in temporary directories, removes the ALSA link and checks dynamic imports. The separate [duplex trial](#one-period-trial) uses linked ALSA doubles and requires an ordinary account without `/dev/snd`. None is a new production command. No automatic gain, listening preset, encoded playback, trained model or desktop control was added.

### Q03–Q07

* [Q03 reconstructed peak](../../../tests/peaks.py) started with a sample-only peak of 0.5656854249536991 that failed the greater-than check. Equal end maxima invalidated an initial unique-time assumption. A separate final pair locates the maximum at input frame 4095.5. A symmetric Blackman-windowed sinc with 16 frames of delay, a 33-frame ring, exact sample phase, normalized phase sums and complete zero-extended tails matched direct scatter convolution within 10⁻¹¹ absolute error on the short vectors. At rates 44100, 48000, 88200 and 96000 Hz the factors were 8, 4, 4 and 2. Worst under-read against a Python 32× radius-48 interpolation over 18 phase and frequency cases per rate was 1.217804, 1.217804, 1.217804 and 2.154900 dB. Both designs share a window family. The independent reference has its own error. No protective allowance is established.
* The emitted impulse response sampled every Fi/2000 stayed within ±0.01 dB through 0.4225 Fi and below −60 dB from 0.5785 Fi to interpolated Nyquist for each rate. Extending that passband to the original Nyquist failed at about −6.02 dB. Exclude the transition and unsampled extrema from those claims.
* [Q04 segment loudness](../../../tests/loudness.py) originally returned no counts at 399 and 400 ms instead of zero and one complete block. The 48 kHz ten-second case with a two-second quiet lead-in and two four-second plateaus gave 97 integration and 71 range windows. Integrated gates retained 80 then 43, giving −7.137870077 LKFS. Range gates retained 71 then 60, giving 6.298229337 LU for this short segment. The high-rate cases required Q07. See [Q04, Q06 and Q07 methods and costs](rendering.md) for all four rates and rate-specific limitations.
* [Q05 spectrum](../../../tests/spectrum.py) checks unit amplitude at DC, Nyquist and a coherent tone. Doubling DC or halving the coherent tone fails this check. On 137 synthetic windows, comparison with a two-sided Python DFT gave maximum absolute power and density errors of 2.22 × 10⁻¹⁶ FS² and 9.216 × 10⁻¹⁹ FS²/Hz. The nine-point Hann top bin is unresolved. These are selected windows without a retained spectrum, averaging or acoustic calibration.
* [Q06 bypass](../../../tests/render.py) initially missed a changed final sample. The bounded empty or one-bypass plan now checks every byte across the three formats and four rates. A 960000-frame input and 513 taps admit 960512 offline reference frames. Full-tail export is refused. The separately aligned interval starts at 256 and retains 960000. Arbitrary graphs, assets and processing orders remain unavailable.
* [Q07 conversion](../../../tests/resample.py) first refused the 44100 → 48000 boundary impulse. It now retains 4460 aligned frames for 4097 inputs. Shorter kernels missed the experimental stopband target. The selected grid reached −140.8213 dB with worst direct reference error 2.11 × 10⁻¹⁵. The grid and isolated image bins cannot establish a continuous bound.

### Q08–Q10

* [Q08 filters](../../../tests/filter.py) reject the unstable rounded coefficient when 0.999999999 becomes 1 in binary32. Against an independent direct form, maximum sample error was 2.22 × 10⁻¹⁶ FS for the fixed quarter-rate Q=1 cut. The aligned transient reached 1.085786438 FS despite attenuation at the center. Residual energy after the tested tail was 3.855 × 10⁻⁵¹ FS². A five-tap FIR reached 1.25 FS. No arbitrary cascade, partitioned implementation or clipping guarantee is supported.
* [Q09 dynamics](../../../tests/dynamics.py) first left the linked transient at 0 instead of −9 dB. The 48 kHz gain envelope differed by at most 1.59872 × 10⁻¹⁴ dB over 723 frames with 64-frame blocks. Fixed attenuation, a linked compressor and the inclusive future maximum have separate tests. After Q10 rounding, sample excess, reconstructed excess and unknown allowance all reject. No normalization, fast detector or limiter is qualified.
* [Q10 private delivery](../../../tests/export.py) starts from refusal of an occupied name. The original test admitted a fixed 16-byte synthetic result. See the [later plan-bound dry trials](private-delivery.md) for broader fixture coverage. A fresh challenge uses the controlling terminal. File identity, source bytes, parent swaps before creation and after close, masks 000 and 777, replacement, exclusive creation, short writes, storage exhaustion, sync and independent close failures are covered. The initial SIGINT during write killed the process without a report. The trial now settles the finite file and reports completion and cancellation separately. A short write and failure leave seven accepted bytes, with independent closure status. A test build also rejected an invalid string conversion and escaping borrow. The final diagnostic owns the returned text. There is no public export grammar.
* Q10’s separate S16 rounding trial uses ties-to-even. For dither it reserves 1.5 target units on each side and subtracts two successive uniforms per channel using multiplier 48271, modulus 2147483647 and initial states 7 and 83 per trial. A Python sequence checked 512 interleaved zeros twice. Distinct repeatable streams cannot establish statistical independence. See the later [four-band and block-size comparison](peak-budget.md#dither-and-continuity). General export and protective ceilings remain unavailable.
* The first multi-seed control returned 2 because the trial had no seed arguments. The new test-only entry rejects duplicate, zero, invalid and out-of-domain seeds. It checked 16384 rounded values against independently indexed draws and exact rational addition. Each of 32 seed pairs generated 256 stereo frames with a ramp on FL and a decaying sinusoid offset by 0.25 LSB on FR. Undithered FR mean error was −0.181626 LSB. [The fixed test](../../../tests/export.py) sets screening limits on means before comparison. The table gives nominal 95% intervals across these pairs using mean ± 2.04 × sample standard deviation / √32. These descriptive intervals assume independent trials. A deterministic generator, a single pair of stimuli and a single spectral bin limit interpretation.

| Q10 error statistic | Mean | Lower | Upper |
| --- | ---: | ---: | ---: |
| FL bias in LSB | 0.002930 | −0.005849 | 0.011709 |
| FR bias in LSB | 0.002212 | −0.008868 | 0.013292 |
| Mean squared error in LSB² | 0.252733 | 0.248861 | 0.256604 |
| Channel error correlation | −0.001013 | −0.026688 | 0.024661 |
| Ramp and error correlation | 0.002359 | −0.019983 | 0.024702 |
| Fade and error correlation | −0.023744 | −0.051370 | 0.003882 |
| Nyquist bin squared magnitude divided by length in LSB² | 0.194304 | 0.122890 | 0.265719 |

### Q11–Q14

* [Q11 synthetic headphone fit](../../../tests/headphone.py) rejected inversion of a moving −18 dB null. Held-out mean squared error in dB² changed from 0.98375 to 0.065893 for a stable case and from 0.05375 to 0.92875 after a positional change. The latter failed. An early summary scored a shared candidate despite unilateral mismatch. Both the score and rejection now use the per-ear candidate. The owner identified the original 250 Ω DT 1990 PRO, Dekoni Audio Elite Velour pads and inner SB1521 3.5 mm socket. Only headphones are available. Wear, seal, fit, electrical output and acoustic response are pending. No inferred preset, safe level or new hardware claim follows.
* [Q12 spatial controls](../../../tests/spatial.py) reject changed order, polarity, delays, conflicting renderers and return swaps. Generated impulse checks cover six isolated feeds. At Fi/4 the toy sum was 1 aligned, 0.75 attenuated, approximately zero reversed and 0.707107 delayed by one frame. These checks establish neither actual crossover semantics nor a measured return. No SOFA file or physical speaker trial was used.
* [Q13 comparison](../../../tests/codecs.py) initially accepted 959 retained frames for 960. A synthetic 14-byte header and Python zlib 1.3 level 6 surround 48 kHz stereo S16 with eight skipped and three padded frames. The 3840-byte source became 3902 bytes, with zero changed frames. A 48-frame concealment changed 48 frames. In a local repeat of `compare(MASTER, packet(MASTER))`, 30 warm in-process CPU measurements gave a median 1372.3805 µs and maximum 2165.251 µs. A separate tracemalloc invocation peaked at 304869 bytes. These figures include compression and validation and exclude process startup. No real audio codec, streaming or perceptual result follows.
* [Q14 restoration](../../../tests/restoration.py) used generated integer references with seeds 17 and 23. A stale one-frame offset gave squared error 7264831168. For seed 17 the exact one-tap echo model reduced far and overlap error from 3496008148 to zero. The recalibrated path changed 623612721 to zero. Clean input stayed exact. Gap error fell from 96305996 to 57177128, while noise and clipping errors stayed at 327680 and 174586869. Ambiguous or missing alignment is refused. No human speech, private recordings, adaptive multi-path result or recording authorization followed.

### Q15–Q17

[Q15 paired measurements](../../performance.md#file-analysis-cost) preserve the serial reference. On the final build the full-scale 96000 Hz ten-second stereo S32 case used median CPU 10.9300 / 27.4615 ms for validation / analysis, elapsed p95 20.4082 / 52.0748 ms and median peak 10072 / 10492 KiB. The 24-bit native preview had a paired +1.0275 ms median CPU regression. Its first comparison also regressed. No optimization, host-wide speed or hardware deadline claim follows. The initial child-mutation negative control escaped detection when stdout matched. The timing helper now verifies the input bytes after every child. Local comparison files remain in `build/q15-F8Y27U1e/` and `build/q15-P163S8Vv/` in chronological order.

Q16 is blocked independently of permissions. The existing single-owner [native loop](../../../src/audio.blood) can request the [whole prepared block](../../../src/signal.blood) before observing cancellation at [readiness](../../../src/ready.blood). Each of three repetitions on a simulated duplex path gave these accepted playback / capture counts. The second case accepts the full request and then simulates timeout. The first raises SIGINT within the write. A peer read can begin before the next observation. Neither case reached drain. These are accepted counts with no bound on downstream hardware delay.

| Period / buffer | Interrupted | Willing fixture |
| --- | ---: | ---: |
| 32 / 64 | 37 / 32 | 64 / 0 |
| 32 / 128 | 37 / 32 | 128 / 0 |
| 128 / 512 | 37 / 37 | 512 / 0 |

```sh
test ! -e /dev/snd && PYTHONPATH=tests python3 -B - <<'PY'
from pcm import Pcm
for period, size in ((32, 64), (32, 128), (128, 512)):
    for case, error in (("cancel-transfer", "canceled by signal"), ("clock-late", "playback timeout")):
        for _ in range(3):
            t = Pcm()
            t.setUp()
            try:
                data = t.root / "accepted"
                t.audio("duplex", "--period", str(period), "--buffer", str(size),
                        "--apply", case=case, error=error, samples=data)
                print(period, size, case, len(data.read_bytes())//4, t.diagnostic)
            finally:
                t.doCleanups()
PY
```

### One-period trial

[The non-shipping experiment](../../../tests/period.py) builds two linked executables with simulated ALSA interfaces and one transfer owner each. The control retains the native loop. The trial changes a temporary copy only, fails if any source anchor is ambiguous, limits each playback submission to the remaining block or one period, whichever is smaller, and checks the cancellation descriptor and mixer guard around transfers and drain. The capture request already fits one period. The production source and reviewed rendering block size stay unchanged.

```sh
test ! -e /dev/snd && test "$(id -u)" -ne 0 && BLOOD_JOBS=2 python3 -B tests/period.py -v
```

The first regression on the linked fixture `08b24193131ea08c20ed2c3ff232f836c2e3fddf6eda5633906ac7514151809d` expected 32 playback and zero capture at 32/128. It got 37 and 32. Expanded cases failed 14 times before the trial. A missing pending-drain stimulus separately returned 0 instead of cancellation. Seven tests now pass. These results use simulated 48000 Hz stereo S16 only.

| Stop during a full write, both directions ready | Control playback / capture | Trial playback / capture |
| --- | ---: | ---: |
| 32 / 64 | 64 / 32 | 32 / 0 |
| 32 / 128 | 128 / 32 | 32 / 0 |
| 128 / 512 | 512 / 128 | 128 / 0 |

Each row covers both SIGINT and a guard event. The boundary logged request and return independently. For these calls it accepted every requested frame. The trial started no peer read or drain after detecting the event. At 128/512, revocation during readiness or the first EAGAIN accepted zero frames. After EAGAIN a partial write accepted 37/0, and a stop inside the peer read accepted 128/128. At the final write, state inspection and drain, counts were 48000/47872 with respectively zero, zero and one drain calls. During a pending drain with a slower peer, the second state inspection stopped at 48000/13875 with one drain. Timeout and combined XRUN, drop and close failures retain the primary failure and cleanup results.

At 43/129, both full and short transfers accepted identical 192000 playback bytes, SHA-256 `fb8f3bf64ac39f88de53254d6254fb8f62ad9d3fc13e8a32c1b8c67224c5ffba`. The trial covers selected race points. The native control still fails the proposed bound. No conclusion follows about downstream queues, hardware time, general route behavior or safe deployment. Q16 still requires a qualified offline chain, the applicable T01–T20 gates and separate scoped authority.

## Peak and duplex process costs

[The benchmark](../../../tests/quality_cost.py) first failed to reject a changed last byte and a missing transfer attempt. It now verifies both, tests an actual short run and compares the exact outputs within each workload. Run from the root in an ordinary account with sound devices hidden. A separate temporary directory keeps raw times without overwriting earlier measurements.

```sh
set -e
test ! -e /dev/snd
test "$(id -u)" != 0
export BLOOD_JOBS=2
make build/version.blood build/pcm.so build/analysis_io.so
python3 -B tests/quality_cost.py --test
results=$(mktemp -d build/quality-cost-XXXXXXXX)
python3 -B tests/quality_cost.py > "$results/times.json"
sha256sum "$results/times.json"
```

On 2027-01-01 UTC the two runs below used the same Intel i9-9900K, 16 available logical CPUs, powersave governor, Linux x86-64, generic Blood executable settings and compiler versions [above](#offline-analysis). No host tuning. Address space, data and CPU time were unlimited, soft stack 8388608 bytes and soft file limit 4096. Each row used two warm-up pairs and 30 measured pairs with alternating order, one process at a time. Builds are outside timers. Elapsed time uses CLOCK_MONOTONIC. CPU is child user plus system time. Per-process times include startup, checks, I/O and exit. The JSON retains warmups, faults, context switches, observations, hashes and summary data.

Each cell lists control / trial. Times are ms, memory is KiB. CPU, elapsed and peak memory columns give medians. MAD is median absolute deviation. p95 is the 29th of 30 sorted elapsed times. The last column is the median of within-pair CPU differences. The measurements cannot establish rare tails, computation alone, per-period deadlines, physical latency or portable speed. No optimization was selected.

* **Q03** compares the validation control with validation plus the finite estimator on 8193 S32 stereo frames. Only the last two FL words and FR words 4095 and 4096 are nonzero, respectively 0.75 and −0.5 full scale. Maxima occurred at 8191.5 and 4095.5 input frames. Sample peaks and indices agreed exactly with the independent calculation. The largest observed differences were 4.45 × 10⁻¹⁶ full scale and 4.45 × 10⁻¹⁵ dB or less. Both builds exited 1 on interrupted input and stopped by SIGINT at output without writing a summary. The test estimator omits the control's input error text. No cancellation claim during reconstruction. This is a cost comparison between different reports. It excludes the Python interval reference.
* **Q16** compares the [linked control and one-period trial](#one-period-trial) at 43/129. Each completed 48000 frames per direction. Logged runs include a PTY and a file open, write and close for each attempt. Full transfers required 1490 / 2234 calls and short transfers 2789 / 2789, including one EAGAIN per direction in the latter case. Profile runs collect VmHWM and thread clocks in place of attempt logging. They check byte equality and call count but bypass the injected stop boundary. Both are needed. Before timing, a stop inside a full write and an injected guard event each yielded 129/43 for the control and 43/0 for the trial. The difference in accepted counts is intentional.

### Repeat at 03:18:19 UTC

The one-minute load changed from 14.20 to 12.58. The earlier build suite had ended. Some focused checks overlapped the start. Even here a single 88.2 kHz validation took 69.5968 ms. The linked fixture sources include the export cleanup fault hooks, inactive during these trials.

| Workload | CPU | CPU MAD | Elapsed | p95 | Maximum | VmHWM | Max VmHWM | Paired Δ CPU |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| peaks-44100 | 1.0490 / 3.6945 | 0.0935 / 0.0870 | 1.2017 / 3.8720 | 1.4739 / 5.1902 | 1.4925 / 5.3199 | 2620 / 2636 | 2640 / 2672 | +2.6745 |
| peaks-48000 | 1.1275 / 2.4720 | 0.1955 / 0.1170 | 1.3124 / 2.6554 | 1.8560 / 3.7542 | 1.9603 / 3.7767 | 2620 / 2636 | 2640 / 2672 | +1.3325 |
| peaks-88200 | 1.0295 / 2.4045 | 0.0885 / 0.1020 | 1.1864 / 2.5783 | 1.6922 / 3.1881 | 69.5968 / 3.3507 | 2604 / 2666 | 2640 / 2672 | +1.3640 |
| peaks-96000 | 1.0685 / 1.7610 | 0.0765 / 0.0630 | 1.2479 / 1.9493 | 1.6136 / 2.9176 | 1.6623 / 2.9549 | 2636 / 2636 | 2640 / 2672 | +0.7360 |
| period-full-logged | 11.6805 / 19.5955 | 0.4655 / 0.5950 | 11.9813 / 19.8780 | 14.2833 / 24.6282 | 20.9978 / 29.6789 | — | — | +7.6715 |
| period-short-logged | 18.7140 / 24.5330 | 0.5415 / 1.0615 | 19.0347 / 24.8267 | 21.8684 / 27.5630 | 23.5205 / 28.1846 | — | — | +5.6420 |
| period-full-profile | 5.8735 / 10.9455 | 0.1975 / 0.2800 | 6.1299 / 11.2524 | 9.3522 / 16.1559 | 9.4617 / 16.4413 | 3872 / 3872 | 3960 / 3964 | +4.9645 |
| period-short-profile | 9.4085 / 15.7910 | 1.7970 / 2.4005 | 9.9577 / 16.5671 | 12.6522 / 19.3147 | 13.4424 / 19.7398 | 3868 / 3858 | 3960 / 3956 | +5.7210 |

### Concurrent build comparison at 03:12:33 UTC

Other builds and tests ran concurrently, and the one-minute load changed from 16.14 to 19.92. This run predates the export cleanup hooks. The linked fixture hashes differ. Keep both runs separate. Neither the cause of an individual delay nor an improvement from a particular code change can be inferred across runs.

| Workload | CPU | CPU MAD | Elapsed | p95 | Maximum | VmHWM | Max VmHWM | Paired Δ CPU |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| peaks-44100 | 1.7250 / 6.6790 | 0.0690 / 0.3770 | 4.7165 / 16.7566 | 98.4223 / 81.0642 | 115.1658 / 135.6529 | 2604 / 2660 | 2640 / 2672 | +4.9795 |
| peaks-48000 | 1.6560 / 4.3160 | 0.0930 / 0.1610 | 3.3471 / 7.0649 | 11.0799 / 12.7269 | 25.7241 / 14.1246 | 2604 / 2652 | 2640 / 2672 | +2.5900 |
| peaks-88200 | 1.7105 / 4.3415 | 0.0955 / 0.1190 | 5.3218 / 8.1762 | 12.3531 / 21.1420 | 15.0320 / 26.5220 | 2604 / 2636 | 2640 / 2672 | +2.5095 |
| peaks-96000 | 1.5920 / 3.0420 | 0.0630 / 0.1010 | 3.9524 / 5.9829 | 8.1061 / 10.7481 | 14.8096 / 15.0213 | 2634 / 2636 | 2640 / 2672 | +1.4165 |
| period-full-logged | 18.7505 / 30.4540 | 0.7390 / 0.8395 | 22.2181 / 35.6155 | 29.9493 / 59.8177 | 32.3146 / 59.8505 | — | — | +12.0635 |
| period-short-logged | 29.1280 / 38.1800 | 1.1910 / 1.0335 | 34.5095 / 47.0030 | 108.6912 / 62.2526 | 139.6685 / 83.6094 | — | — | +8.2100 |
| period-full-profile | 9.6300 / 17.0360 | 0.1845 / 0.4665 | 16.3009 / 26.4851 | 48.5428 / 64.1224 | 57.0493 / 71.1622 | 3860 / 3892 | 3968 / 3992 | +7.4195 |
| period-short-profile | 12.8880 / 20.3960 | 0.3125 / 0.4220 | 20.8361 / 30.0588 | 47.3413 / 77.0062 | 87.2320 / 85.6540 | 3866 / 3864 | 3948 / 3972 | +7.4640 |

Local evidence under `build/` stays outside both packages.

| Trial | File | SHA-256 |
| --- | --- | --- |
| Repeat | `quality-paired-cb8cad47-8379-4f0b-ab32-cc52e9ee5059.json` | `9292607b116fa0f0d20a654b23574672e4004025d1f57604016c7aca7428377b` |
| Concurrent | `quality-paired-59f19f11-1f86-4454-b285-20f00b7ec6f3.json` | `1b7e9d9d9bb1b8b5e57c3a759e36b345d34a6d6ecd218535b5cf9867aec19ce3` |
| Earlier Q03 pilot | `q03-paired-2df0b796899343a18451fdceee5af542.json` | `36befa2d2616211dd2c5b8a2923836d512623f41bfe630c16a05c893a48758f4` |

The pilot paired CPU deltas at increasing input rates were +2.6085, +1.3780, +1.3720 and +0.6980 ms. Its first standalone Aegis receipt failed because the ignored output matched no rule. A joint scan covered the documentation and local results for the evidence update. Rule claims do not approve the work or qualify the measurements. A preliminary duplex timing check in memory also showed more CPU work and a 75.041 ms short-control outlier. Raw samples from that preliminary check were not retained. Use the two recorded series for comparisons.
