# Reproducing the linked receiver for offline transfer tests

## Question

The original series below covered five executables. The current command also builds a [sixth for partial reads](retries.md#fixed-paths-and-the-sixth-build). The new series includes all five historical hashes, 1320 measured pairs and three elapsed intervals above the nominal period. Keep those results separate from this earlier run.

**2027-01-01 UTC, Q15–Q17.** The [transfer experiment](duplex.md) and [consent checks](dry-review.md) use a disposable build with two simulated sound interfaces and a simulated receiver. The [builder](../../../tests/build_receiver.py) compiles from a fresh directory with debugging symbols. Different temporary directory names have affected both diagnostic strings and debug data. This complicates identifying the tested executable after a rebuild even when the sources match. Check whether the complete file can be reproduced across unrelated temporary roots while retaining symbols and the same simulated boundaries.

The previous [comparison](evidence.md#work-after-the-first-merge) identified changes to a debug name offset as well as paths and build ID. A further rebuild on `d6473e0` produced `5243987b9d7de966d4bab644cfa8a1d1014eb8b3e1ab0d4df5d32490d6c542b6`. Compared with the saved `62283712` executable, the differing sections were the build ID, read-only data, debug lines and debug strings. The last three had 16, 16 and eight differing bytes. In a diagnostic comparison replacing only the temporary root in memory eliminated all of those differences. The intermediate `3c6d6148` file also had 28 differences in the debug information section. Preserve all three files. Neither comparison is byte equality. The development CLI, desktop executable and three shared fixtures still matched their saved copies.

## Checks before changing the build

1. Exercise the builder as a subprocess on the actual sources under two fresh roots of different lengths with independent caches. Check the CLI help and version, the actual linked simulated definitions, full symbols, source line information, absence of the unique temporary build path and every byte including the build ID. Do not strip or post-process either executable. Require the original bytes to differ first. Include a directory containing a space.
2. Inspect `blood guide ffi` for the supported project options on Blood 0.0.29 and `clang-19 --help` for this host's 19.1.1 driver. The [Clang 19.1.0 reference](https://releases.llvm.org/19.1.0/tools/clang/docs/ClangCommandLineReference.html) describes `-ffile-prefix-map` for macros and debugging paths. Check this actual compiler. Do not modify the host toolchain, production manifest, flags, binaries or any device behavior.
3. Validate both the ordinary builder and each overlay used for the transfer and consent comparisons. Compare clean builds, verify that distinct changes remain distinguishable and re-run the fixture tests. Keep all prior experimental hashes and timings attached to their own builds. Only rerun a comparison under the new hashes after both sides are reproducible. A matching fixture pair qualifies no live operation and cannot replace the separate independent development archive checks.

## Fixed input directory in private namespaces

Before the change the [builder](../../../tests/build_receiver.py) passed help and version checks in both fresh trees and still returned different executable hashes. Blood refused Clang's file prefix option in the temporary manifest. Inspection showed a second source of variation. The compiler itself recorded its working directory as the Blood compilation directory. The test does not pass the rejected option or change the normal `build/ae7-receiver-test` recipe.

The [separate build test](../../../tests/fixture_builds.py) requires the existing optional bubblewrap isolation support. The same build routine compiles the same staged source at `/work/fixture` twice with private caches and different underlying directories, one with a space. Each invocation uses a separate network, filesystem and device namespace. Only its new scratch directory is writable on the host. Check the complete bytes, debug sections, linked definitions, unchanged help and version, and absence of the original temporary directory. Return the SHA-256 only for an exact pair. Require distinct binaries across the receiver, one-period, dry binding, fresh challenge and expiry-guarded variants. Earlier experiments still retain their original hashes. Ordinary builds in differently named directories can still vary.

The first attempt to create the namespace inside the outer sandbox failed to create a NETLINK_ROUTE socket. A separate invocation with permission for the private namespace ran successfully. On a build failure the first runner propagated the external diagnostic and Python traceback. A [public refusal test](../../../tests/period.py) with an external process returning an error now requires a fixed diagnostic and empty stdout. The same applies if the process succeeds without a linked output. A failed namespace is a missing check. Never substitute an unsandboxed execution.

## Repeating the transfer comparisons

After verifying all five pairs, use only their matched bytes for a new isolated run. Keep the existing [four-rate duplex](duplex.md) and [nine-workload authority](dry-review.md) controls. Compare the receiver with the one-period trial and then each successive dry binding, fresh challenge and guard with the immediately preceding build. Use two warm-up pairs followed by two functional pairs first. For the measured run use 30 alternating pairs per setting and comparison. Require the original frame, cancellation, poll, drain and cleanup checks. Keep output hashes, interrupted cases and matched controls. Check the binaries again after observation. Reject a mismatch before admitting timings. No concurrent project build during measurement.

These checks measure only synthetic boundaries inside the isolated environment. Charge the full child process for each measured invocation. Record build and namespace setup separately from timed work. Keep the historical measurements separate since different binary bytes and host conditions can both affect costs. A lower median alone cannot change any production loop, guard, period or permission.

## Repetition on 2027-01-01 UTC

**All five pairs were byte-identical within each pair.** Every variant had a distinct SHA-256. The original isolated receiver probe, the five-pair check and both timing runs matched on the receiver. The other four executables matched across the three runs covering them. Ordinary builds with variable directory names retain their original limitation.

A subsequent builder check on `99caf94` first rejected more than one per-module change with `TypeError`. The builder now takes the edits for each temporary source file separately. The five variants below edit only the audio module or none. I repeated `python3 -B tests/fixture_builds.py` and recovered all five original hashes. A separate ordinary build at a new temporary path changed from `4f38c2d1f22a56b4b7ca8d3a51b6f70b3ef172c609ae8fbc0e93b03dcc5b6caf` to `f3957cbac69f41ef546a8092e37729e00f0bc42c7ce6bc3026ce46f51f5ad614`. Both are retained locally. The three builder, 25 CLI and 12 optical tests passed.

The first `python3 -B tests/fixture_builds.py --runs 2` exited 2 because the timing option was missing. [Public tests](../../../tests/period.py) now check invalid counts and combined options before launch. A simulated external process with different bytes between builds prevents timing. A wrong executable digest prevents reporting. A [separate worker](../../../tests/fixture_cost.py) first failed its direct invocation test because the file did not exist. It now refuses execution without the private read-only program mount. All three receiver build tests passed. The outer sandbox denied separate namespace launches again. The successful runs used permission to start isolated bubblewrap processes. No unrestricted fallback was used.

### Reproduction and identity

Use the [ordinary offline account](../progress.md#inputs-and-offline-verification) with the same tools and bubblewrap available. The final commands print JSON. Preserve the measurements separately and check failures before using any output. There is no switch for media or executable paths. Neither linked programs nor reports are packaged.

```sh
export BLOOD_JOBS=2
make build/version.blood build/ae7
python3 -B tests/period.py -v ReceiverBuild
python3 -B tests/fixture_builds.py --case receiver
python3 -B tests/fixture_builds.py
python3 -B tests/fixture_builds.py --runs 2
python3 -B tests/fixture_builds.py --runs 30
```

| Measured input | SHA-256 |
| --- | --- |
| Working inputs on `879044ff5c3ba9ade8aa252bb5577a7e575e7b58` | `a5b480607c1bd2289fc15c937c8e41f0f2dfb1f68c97a57433beb054c4a86306` |
| Development CLI reference | `716196a7942e0a3c1c3ece664708ddb3ff7d3e0522abfd1ffe527095b430cce8` |
| receiver | `a7ae6cd67c735f14f252e398d654020fec2f531b54d7870922fbba579c353ae8` |
| period | `6d44702b29a005874486839d2724135c625c59ce8a6f05ad00493bca8ed4dc58` |
| bound | `9dddb2aad9882890df6e4481df01107fdf6d6c93bb7fc953e258ddd67ddca9cf` |
| fresh | `9db4e6f935ae474a5e1db44de5be71bb037884e859844a14c3fa23d5a2f10713` |
| guarded | `7f8b3c5c5d954ae9ad66ad3ee33b5b2c3640342856f8f24264fa20964564c5c3` |
| Local functional `build/receiver-smoke-8f0bb00b-9ea3-44dd-b6bd-3afafe440587.json` | `e2dc7d6ec943c4df40b684987244a9d03d72b0b9afa4f9fa2a61d8f658e3f259` |
| Local measured `build/receiver-measured-0e9c9dbe-518d-40ef-b42f-532daee6a161.json` | `44b9a85ea5009b7736b65dfb413749ed82905561ccafffd3248b99aaae1be7f8` |

The measured checkout had the same [input digest](../progress.md#inputs-and-offline-verification) before and after, including other pending test changes. The development CLI and all three ordinary shared fixture hashes remained unchanged. No data from user devices or media were used. Only generated samples ran on the linked doubles.

### Measurement boundaries

The 70 functional pairs overlapped other tests. Use only the 30-pair series for timings. All 1050 measured pairs used the same binary hashes, accepted file hashes and interrupted prefixes as the shorter run. The full series used generic Blood 0.0.29, Clang 19.1.1 and ALSA 1.2.11 on Linux 7.0.0-56-generic, x86-64 Intel i9-9900K with 16 available logical CPUs. The visible policy was powersave and balance_performance. CPU, data and address space limits were unlimited. Stack and descriptor soft limits were 8 MiB and 4096. Cgroup ceilings were unavailable.

Cold builds and their checks took 106.406842 s in total. Separate measurement namespace launch through the first digest checks took 0.136039 s. Completion including the final in-namespace digest check and returning data took 0.157877 s. The observation interval was 10:08:57–10:10:33 UTC with one-minute load 6.37 to 9.69. The monotonic clock reported 1 ns resolution. During the measured command no other project builds ran. Each pair charges process launch, simulated boundary, terminal and cleanup. The command retains raw per-process and per-turn measurements. Treat the terminal response and files in the private namespace as synthetic inputs. The full series saw 1 major and 1497680 minor faults, 3181 voluntary and 1738 involuntary switches.

Within each table, columns show control / trial. Times are ms with CPU median, median paired CPU difference and 10th through 21st ordered differences, CPU median absolute deviation, median elapsed, nearest-rank elapsed p95 and maximum elapsed. Peak memory shows maximum process VmHWM in KiB. Warm-ups and correctness probes are excluded. The three dry comparisons use the [existing nine workloads](dry-review.md#matched-costs). Each comparison uses its own matched control. Do not subtract across tables.

## One-period duplex results

In the untimed cancellation checks with a willing boundary at period 43 and capacity 129, both SIGINT and the mixer event left 129 playback and 43 capture frames on the original loop. The trial stopped at 43 playback frames and zero capture. Its accepted bytes matched the original prefix, SHA-256 `58f218aeb259309eeb545345a8f5c715987967b0ec724806d448394da578d0b0`. The late queue, partial transfer and drain cases passed on these builds as well. The timing runs accept at most one period per direction even on the control. They cannot reproduce a stop race by themselves.

The [four settings](duplex.md#behavioral-checks) used period / buffer pairs 32/128, 43/129, 128/512 and 512/1024 in order. Both arms matched the entire accepted stream in each session. The first pair of tables compares receiver / period with and without clock sampling. No real-time pacing was applied.

### Duplex, equal service

The 120 pairs recorded 38517 minor and 0 major faults, 240 voluntary and 141 involuntary switches across both arms.

| Hz | CPU | Δ CPU (interval) | CPU MAD | Elapsed | p95 | Maximum | Peak KiB |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 44100 | 6.6830 / 11.2185 | +4.5275 (+4.4900 to +4.5970) | 0.0955 / 0.1210 | 6.9493 / 11.4630 | 7.3331 / 12.3207 | 7.7445 / 13.5514 | 4024 / 4040 |
| 48000 | 6.1540 / 9.8715 | +3.7020 (+3.6620 to +3.7550) | 0.1160 / 0.1425 | 6.3632 / 10.1021 | 6.9745 / 10.9385 | 7.0856 / 11.2516 | 4036 / 4020 |
| 88200 | 5.4465 / 7.8120 | +2.3670 (+2.3320 to +2.4080) | 0.0720 / 0.0815 | 5.6566 / 8.0444 | 6.1667 / 8.5248 | 6.1791 / 9.1089 | 4040 / 4044 |
| 96000 | 4.3660 / 4.9850 | +0.6495 (+0.6100 to +0.7060) | 0.0830 / 0.0385 | 4.5953 / 5.2057 | 4.8913 / 5.5590 | 5.0123 / 5.6361 | 4044 / 4040 |

### Duplex, equal service with turn clocks

The 120 pairs recorded 39652 minor and 0 major faults, 240 voluntary and 132 involuntary switches across both arms.

| Hz | CPU | Δ CPU (interval) | CPU MAD | Elapsed | p95 | Maximum | Peak KiB |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 44100 | 7.5090 / 12.0255 | +4.5040 (+4.4570 to +4.5850) | 0.0700 / 0.0835 | 7.7489 / 12.2806 | 8.2192 / 12.6157 | 8.2416 / 12.6298 | 4068 / 4068 |
| 48000 | 6.8230 / 10.5835 | +3.6975 (+3.6420 to +3.7630) | 0.0725 / 0.1120 | 7.0686 / 10.8377 | 7.5711 / 11.5948 | 7.6691 / 11.5993 | 4068 / 4060 |
| 88200 | 5.8895 / 8.2125 | +2.3470 (+2.3030 to +2.3890) | 0.0945 / 0.0730 | 6.1167 / 8.4480 | 6.4796 / 8.8272 | 6.6065 / 9.1742 | 4052 / 4020 |
| 96000 | 4.4610 / 5.1250 | +0.6795 (+0.6450 to +0.7100) | 0.0520 / 0.0800 | 4.6825 / 5.3524 | 5.1285 / 5.9058 | 7.1724 / 8.3742 | 4052 / 4052 |

### Turn costs

Each group gives pooled elapsed and thread CPU p50 / p95 / p99 / maximum in µs. The last columns count elapsed / thread intervals strictly exceeding P/F and give the longest separate drain interval in elapsed µs. The two modes cover 240 measured pairs. Only the clocked mode contributed the 202440 data turns and 480 additional drain intervals. The intervals in one process are correlated.

| Hz | Arm | Turns | Elapsed µs | Thread µs | Above P/F | Drain maximum µs |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 44100 | control | 41370 | 3.648 / 4.440 / 6.097 / 34.677 | 3.648 / 4.439 / 6.099 / 33.904 | 0 / 0 | 132.710 |
| 44100 | trial | 41370 | 6.898 / 8.222 / 10.433 / 71.379 | 6.898 / 8.216 / 10.447 / 39.566 | 0 / 0 | 138.733 |
| 48000 | control | 33510 | 3.817 / 5.254 / 6.688 / 42.800 | 3.817 / 5.256 / 6.690 / 30.969 | 0 / 0 | 152.922 |
| 48000 | trial | 33510 | 7.095 / 8.726 / 11.218 / 49.404 | 7.095 / 8.730 / 11.218 / 42.203 | 0 / 0 | 153.406 |
| 88200 | control | 20700 | 4.818 / 6.648 / 8.796 / 27.713 | 4.818 / 6.648 / 8.814 / 23.385 | 0 / 0 | 122.679 |
| 88200 | trial | 20700 | 8.144 / 10.387 / 12.616 / 226.500 | 8.144 / 10.388 / 12.606 / 42.347 | 0 / 0 | 141.995 |
| 96000 | control | 5640 | 11.568 / 16.107 / 22.076 / 43.957 | 11.567 / 16.099 / 21.943 / 43.628 | 0 / 0 | 249.729 |
| 96000 | trial | 5640 | 15.128 / 21.032 / 28.958 / 55.102 | 15.129 / 21.019 / 28.457 / 50.369 | 0 / 0 | 218.872 |

Per-session differences below use the same paired order statistics on 30 sessions at each rate. Polls are median counts. Time columns give changes in session p99 in µs. Peak changes are in KiB.

| Hz | Polls | Δ elapsed p99 | Δ thread p99 | Δ peak |
| ---: | ---: | ---: | ---: | ---: |
| 44100 | 1383 / 6908 | +4.3925 (+3.6360 to +4.7690) | +4.4005 (+3.6470 to +4.7770) | -46.0000 (-72.0000 to +0.0000) |
| 48000 | 1121 / 5598 | +4.3170 (+4.0340 to +4.7270) | +4.3210 (+4.0310 to +4.7850) | +2.0000 (-20.0000 to +28.0000) |
| 88200 | 694 / 3463 | +3.7615 (+3.5320 to +4.2460) | +3.7370 (+3.3960 to +4.2120) | -12.0000 (-68.0000 to +8.0000) |
| 96000 | 192 / 953 | +7.7095 (+6.0870 to +9.2870) | +6.8485 (+4.9560 to +8.1680) | +16.0000 (-52.0000 to +32.0000) |

The turn clocks and trace had their own cost. These are paired CPU differences for timed minus paced in ms within each arm.

| Hz | Original | One-period |
| ---: | ---: | ---: |
| 44100 | +0.8455 (+0.7580 to +0.8950) | +0.8310 (+0.7410 to +0.8770) |
| 48000 | +0.6750 (+0.6170 to +0.7040) | +0.6555 (+0.5750 to +0.7260) |
| 88200 | +0.4485 (+0.3870 to +0.4690) | +0.3870 (+0.3600 to +0.4790) |
| 96000 | +0.1165 (+0.0720 to +0.1790) | +0.1270 (+0.0930 to +0.1780) |

Every one-period comparison increased median process CPU and both session p99 costs. Without per-turn clocks the paired CPU changes were +4.5275, +3.7020, +2.3670 and +0.6495 ms respectively. No data interval exceeded the arithmetic nominal period here. The result leaves hardware slack and downstream delay unknown. The original loop still accepts a larger request. Do not infer a live deadline or a guard change.

## Generated file comparisons

The 810 dry pairs exercised 527777640 accepted playback frames across both arms, including the later failed close and excluding warm-ups. Each process opened and closed the simulated playback endpoint once. The three pre-transfer failures accepted zero frames. A close failure after transfer retained the complete 48000-frame count. Each accepted stream was compared in full before recording its hash. The first comparison uses period / bound. The next two use bound / fresh and fresh / guarded with matched terminal handling.

### Binding the dry plan

The 270 pairs recorded 388274 minor and 0 major faults, 546 voluntary and 289 involuntary switches across both arms.

| Input | Frames | CPU | Δ CPU (interval) | CPU MAD | Elapsed | p95 | Maximum | Peak KiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| one | 1 | 1.5640 / 1.6195 | +0.0665 (+0.0370 to +0.0850) | 0.0335 / 0.0325 | 1.7276 / 1.7746 | 1.9519 / 2.0836 | 2.0561 / 2.1612 | 4032 / 4020 |
| tail | 4097 | 2.1075 / 2.1515 | +0.0585 (+0.0160 to +0.0680) | 0.0320 / 0.0195 | 2.2747 / 2.3321 | 2.4420 / 2.4261 | 2.4642 / 2.5486 | 4068 / 4088 |
| long16 | 960000 | 114.6955 / 117.2560 | +2.4345 (+1.3220 to +2.8970) | 1.3380 / 0.9965 | 114.9751 / 117.5352 | 137.4223 / 126.2296 | 139.4516 / 141.9188 | 7740 / 7796 |
| long24 | 960000 | 121.5640 / 124.1615 | +2.4875 (+2.0350 to +2.8160) | 1.0510 / 1.1085 | 121.8332 / 124.4313 | 126.1184 / 133.4086 | 129.2932 / 143.6457 | 11528 / 11556 |
| long32 | 960000 | 120.1650 / 122.8875 | +1.9345 (+0.9810 to +3.3390) | 1.1595 / 1.8045 | 120.4228 / 123.1564 | 125.9382 / 131.8524 | 126.9046 / 138.5150 | 11516 / 11564 |
| cancel-config | 48000 | 1.9670 / 1.9415 | -0.0440 (-0.1050 to +0.0060) | 0.0610 / 0.0560 | 2.1646 / 2.1471 | 2.5058 / 2.3771 | 2.5417 / 2.3779 | 4392 / 4420 |
| after-map-drop | 48000 | 2.1635 / 2.1210 | -0.0540 (-0.0720 to -0.0180) | 0.0530 / 0.0440 | 2.3861 / 2.3314 | 2.5821 / 2.5460 | 2.5939 / 2.5972 | 4384 / 4428 |
| period-ready | 48000 | 2.2435 / 2.3850 | +0.1475 (+0.0820 to +0.2140) | 0.0675 / 0.0815 | 2.4589 / 2.5775 | 2.7684 / 2.9358 | 2.9320 / 3.1301 | 4384 / 4428 |
| bad-close | 48000 | 7.8375 / 7.9610 | +0.0820 (-0.0470 to +0.1600) | 0.1090 / 0.1140 | 8.1060 / 8.2300 | 11.0590 / 10.2464 | 13.0306 / 14.6988 | 4408 / 4420 |

### A fresh terminal challenge

The 270 pairs recorded 515176 minor and 1 major faults, 1077 voluntary and 466 involuntary switches across both arms.

| Input | Frames | CPU | Δ CPU (interval) | CPU MAD | Elapsed | p95 | Maximum | Peak KiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| one | 1 | 3.2450 / 3.3175 | +0.0540 (+0.0000 to +0.1450) | 0.2250 / 0.1945 | 4.5459 / 4.6425 | 6.0741 / 5.8431 | 6.3180 / 5.9079 | 4036 / 4056 |
| tail | 4097 | 3.6985 / 3.6740 | -0.0300 (-0.1570 to +0.0770) | 0.1615 / 0.2420 | 5.0611 / 5.1190 | 6.2962 / 6.0414 | 6.8257 / 6.3112 | 4100 / 4072 |
| long16 | 960000 | 119.7170 / 121.1060 | +1.3115 (-0.0240 to +1.7560) | 0.8515 / 0.5780 | 121.9675 / 123.1826 | 127.4981 / 125.7217 | 131.2016 / 127.5737 | 7796 / 7792 |
| long24 | 960000 | 126.7670 / 127.5080 | +0.8085 (+0.4470 to +1.3790) | 0.8645 / 1.1585 | 129.4118 / 130.4326 | 139.8304 / 132.9943 | 141.8704 / 140.5957 | 11572 / 11576 |
| long32 | 960000 | 126.7875 / 126.9215 | +1.0785 (-1.0170 to +1.5900) | 3.1190 / 1.6550 | 129.7527 / 130.1059 | 171.9156 / 180.5852 | 180.0721 / 180.8157 | 11552 / 11572 |
| cancel-config | 48000 | 4.3170 / 4.6490 | +0.1835 (-0.1600 to +0.3770) | 0.2465 / 0.4665 | 6.3136 / 6.6304 | 8.2762 / 8.3616 | 8.2808 / 8.5865 | 4424 / 4404 |
| after-map-drop | 48000 | 4.8665 / 4.8315 | -0.0555 (-0.3860 to +0.0110) | 0.4795 / 0.3445 | 7.0963 / 6.9581 | 9.0429 / 9.2118 | 9.1998 / 9.2452 | 4428 / 4420 |
| period-ready | 48000 | 4.7975 / 4.7755 | -0.0070 (-0.1940 to +0.1360) | 0.4380 / 0.3375 | 6.6198 / 6.7877 | 8.8150 / 9.4201 | 9.5603 / 11.1334 | 4424 / 4444 |
| bad-close | 48000 | 11.9815 / 12.9065 | +0.3260 (-0.6710 to +1.0830) | 1.4070 / 1.4585 | 14.0709 / 14.9874 | 20.8348 / 25.2249 | 25.5409 / 25.9090 | 4428 / 4448 |

### Checking expiry before each chunk and plan

The 270 pairs recorded 516061 minor and 0 major faults, 1078 voluntary and 710 involuntary switches across both arms.

| Input | Frames | CPU | Δ CPU (interval) | CPU MAD | Elapsed | p95 | Maximum | Peak KiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| one | 1 | 4.5875 / 4.4090 | -0.2155 (-0.2600 to +0.0080) | 0.3650 / 0.2100 | 6.8899 / 6.6720 | 8.2545 / 8.0470 | 8.6940 / 8.0566 | 4052 / 4008 |
| tail | 4097 | 4.6105 / 4.6555 | +0.0425 (-0.1080 to +0.3020) | 0.1390 / 0.1535 | 6.5879 / 6.6166 | 7.7515 / 7.3170 | 7.9369 / 7.7488 | 4096 / 4096 |
| long16 | 960000 | 137.6845 / 135.9015 | -2.6275 (-6.4530 to +5.2160) | 9.0075 / 10.9035 | 140.2590 / 138.2422 | 185.2387 / 179.7107 | 186.2994 / 181.8824 | 7788 / 7788 |
| long24 | 960000 | 144.6470 / 144.8215 | +1.3410 (-4.9320 to +5.9250) | 8.6915 / 10.3055 | 148.0074 / 147.5764 | 210.4057 / 211.2045 | 211.6082 / 220.1129 | 11540 / 11572 |
| long32 | 960000 | 140.5720 / 141.2030 | -1.8515 (-7.1620 to +3.5780) | 13.9145 / 10.5015 | 143.7128 / 144.9144 | 179.1476 / 182.6952 | 183.0196 / 187.7574 | 11564 / 11576 |
| cancel-config | 48000 | 4.0940 / 3.9535 | -0.1250 (-0.3480 to +0.0760) | 0.2595 / 0.1510 | 5.9545 / 5.7729 | 7.1307 / 6.8230 | 7.1741 / 7.6353 | 4424 / 4448 |
| after-map-drop | 48000 | 4.5725 / 4.5225 | -0.0130 (-0.2360 to +0.3150) | 0.3485 / 0.3325 | 6.4779 / 6.4400 | 7.8600 / 8.1875 | 7.8674 / 8.8896 | 4412 / 4416 |
| period-ready | 48000 | 4.2730 / 4.4165 | -0.0020 (-0.1080 to +0.2300) | 0.3150 / 0.4535 | 5.9956 / 6.1405 | 7.1335 / 7.0978 | 7.1589 / 7.1420 | 4444 / 4456 |
| bad-close | 48000 | 10.2705 / 10.1220 | -0.0560 (-0.2410 to +0.2200) | 0.5025 / 0.4480 | 12.1372 / 11.8346 | 13.7124 / 13.9287 | 14.5900 / 15.3197 | 4448 / 4448 |

### Additional polling

Apply the [same comparison limits](native-cost.md#scalar-trial-conditions) as in the previous expiry test, namely the non-target CPU interval upper end, elapsed p95 and peak memory criteria. Additional preparation and loop columns below are median owner-thread CPU in ms before the first attempted write and between that write and close. When no data call occurred neither interval was measured. A reported zero in those rows is a placeholder. Counts are per process.

| Input | Accepted | Calls | Polls | Preparation | Loop | Outside |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| one | 1 | 2 | 12 / 14 | 0.2893 / 0.2743 | 0.0908 / 0.0881 | none |
| tail | 4097 | 128 | 390 / 393 | 0.2752 / 0.2806 | 0.5420 / 0.5452 | CPU |
| long16 | 960000 | 29768 | 89310 / 89546 | 3.3138 / 2.7220 | 120.8381 / 120.1432 | none |
| long24 | 960000 | 29768 | 89310 / 89546 | 4.6284 / 4.7859 | 121.5665 / 122.7489 | none |
| long32 | 960000 | 29768 | 89310 / 89546 | 3.3689 / 4.2051 | 119.9658 / 118.8879 | none |
| cancel-config | 0 | 0 | 0 / 0 | 0.0000 / 0.0000 | 0.0000 / 0.0000 | none |
| after-map-drop | 0 | 0 | 0 / 0 | 0.0000 / 0.0000 | 0.0000 / 0.0000 | CPU |
| period-ready | 0 | 0 | 3 / 16 | 0.0000 / 0.0000 | 0.0000 / 0.0000 | CPU |
| bad-close | 48000 | 1490 | 4476 / 4489 | 0.4443 / 0.4393 | 5.5836 / 5.5408 | none |

The guard again added up to 236 polls. On the long 24-bit file the paired CPU interval now spanned −4.9320 to +5.9250 ms. This leaves the earlier adverse result on its own build and host conditions intact. The new run exceeded CPU limits on the tail, map change and readiness interruption. For comparison, the binding trial exceeded those CPU limits on one frame and readiness interruption. The fresh challenge exceeded them on configuration cancellation and failed close, with an additional elapsed p95 flag for the latter. Neither timing nor a synthetic terminal can qualify consent. The [short-read case](dry-review.md#observed-read-boundaries) still allows completion of the current exact read. Blocked file latency, physical queue behavior and observable recovery remain unqualified.
