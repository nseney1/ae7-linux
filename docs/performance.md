# Offline cost and sample fidelity

See the new file measurements below and the earlier [CPU comparison and threading trial](#cpu-review-on-2027-01-01-utc).

## Reconstruction cost

The Q03 study in the source tree at `docs/specs/audio-quality/band-model.md` compared startup and validation with a serial reconstruction, then compared the same binary with and without optional screening. On this host on 2027-01-01 UTC the 960000-frame median CPU cost fell from 2799.86 to 1347.53 ms with screening. Maximum peak RSS stayed at 10128 KiB for both. A follow-up with unequal channels raised p95 elapsed from 65.71 to 76.90 ms. The follow-up failed the stated acceptance rule. Keep serial computation as the reference. The trial is outside the CLI and the model alone cannot provide a protective ceiling.

## Repeating the native comparisons

In the checkout, `python3 -B tests/benchmark.py --cpu --observations --runs 30` includes individual process measurements alongside the normal aggregate results. Run only on the device-free fixtures described below. This checks the current executable. To compare versions, supply a preserved executable and its expected hash with `--compare` and `--sha256`.

On 2027-01-01 UTC, 840 paired runs across 28 simulated workloads matched expected behavior against the preserved pre-analysis binary. A further 100 pairs for the ten-second 24-bit preview showed a median paired CPU increase of 1.082 ms. Even comparing the current executable against itself gave a nonzero difference of −0.134 ms in another run. A scalar word comparison and a generic eight-lane trial both failed to reduce preview cost. Keep the existing reader and the unresolved regression in view. The checkout records individual settings, unfavorable results, uncertainty, accepted bytes and exact commands in `docs/specs/audio-quality/native-cost.md`.

## Snapshot storage

On 2027-01-01 UTC, 3720 paired measurements covered the wide reader, two trial storage or peak changes and eight failure paths. In a 100-pair repeat, indexed writes to a prefilled vector saved 0.408 ms median paired CPU for a 24-bit preview. Short simulated duplex elapsed p95 rose from 6.692 to 7.369 ms. In a separate 30-pair run an invalid first sample raised the maximum process peak from 3028 to 3196 KiB. A trial keeping the wide peak local within each chunk added 0.853 ms of median paired CPU on the preview. Both failed the cost criteria. Repeat from the checkout with `BLOOD_JOBS=2 python3 -B tests/reader_cost.py --runs 30 --indexed --refusals` after the offline fixture build. See `docs/specs/audio-quality/snapshot.md` for successful inputs, all phases, controls, timing overhead and limitations. The earlier preview regression remains open.

## External codec comparison

On 2027-01-01 UTC, two external codec processes operating on 48001 generated stereo S16 frames at 48000 Hz took more CPU than two matched PCM copies through the same tool. The median paired increase over 30 pairs was 4.281 ms for FLAC and 9.741 to 12.789 ms across four Opus rates. Those measurements include child startup and piping. They apply only to the installed comparison tool. See the [precision limits](audio/codecs.md#local-comparison) and the source record in `docs/specs/audio-quality/codec.md`.

## Stereo meter comparison

On 2027-01-01 UTC, 390 paired offline measurements covered conversion, loudness and spectrum experiments. For ten seconds of 96 kHz stereo S32, the meter that first converted to 48 kHz used 727.232 ms median CPU and 17628 KiB maximum peak RSS. Filtering on the original clock used 907.290 ms and 10144 KiB. The median within-pair CPU increase was 169.835 ms. Elapsed p95 went from 918.645 to 1299.977 ms. A shorter 88.2 kHz comparison gave a median change of −1.456 ms. The methods also [differ near the band edge](audio/dynamics.md#loudness). See `docs/specs/audio-quality/meter-comparison.md` in the source tree for the signals, unfavorable results and all 13 controls. No active audio path uses these meters.

## Private dry output

On 2027-01-01 UTC, a test-only executable prepared a generated stereo pattern and, in the delivery trial, rechecked it and saved a new private file after a one-off pseudo-terminal exchange. In 30 alternating pairs at 96 kHz for ten seconds of S32 the delivery cost 6.954 ms more CPU at the median than preview. Maximum delivery elapsed was 1438.419 ms including synchronization. A second run using refusal at the same prompt as the control found 16976 KiB peak memory through review, excluding the subsequent file write. These Linux results depend on storage, load and process setup. The source note at `docs/specs/audio-quality/private-delivery.md` preserves both runs, the launcher's memory overhead and the observed failures.

## In-memory rendering

The source experiment in `docs/specs/audio-quality/chain.md` compared dry and processed bytes on 2027-01-01 UTC. For 8193 generated 24-bit stereo frames at 96 kHz, the 44.1 kHz, 16-bit result included a fixed filter, linked dynamics, conversion, triangular dither and final peak measurement. Median CPU rose from 1.306 to 13.664 ms and elapsed p95 from 1.919 to 18.414 ms. The highest process peak RSS rose from 2964 to 3896 KiB. These 30 pairs include process startup and different amounts of comparison data. No audio was sent to a file or device.

## Lookahead cost

A 2027-01-01 UTC test checked 540 pairs of synthetic maximum detectors against exact stereo answers. For ten descending seconds of 96 kHz audio and 480 frames of lookahead, median CPU was 294.470 ms scanning each window and 43.169 ms with a three-block method. Their highest peak RSS was 17660 and 17664 KiB respectively. A separate block scan took less median CPU but on one dense one-second trial reached 191.645 ms elapsed against a control maximum of 104.406 ms. See `docs/specs/audio-quality/lookahead.md` for every control, tail, work count and memory bound. The measurements include process and file overhead. No live deadline or limiter is qualified.

## Two-pass comparison

On 2027-01-01 UTC, a first reading of ten seconds of generated stereo S16 at 48 kHz took 7.630 ms median CPU. Reading, attenuating, comparing every rounded word to a separate reference, measuring again and checking reconstructed peaks took 80.961 ms. The highest peak RSS rose from 4556 to 8296 KiB. Elapsed p95 rose from 8.128 to 84.943 ms in 30 pairs. The comparison includes an additional file read. See `docs/specs/audio-quality/targets.md` for the shorter and refused requests and the separate nonlinear sampling tests. The CLI has no normalization command.

## Seating experiment

On 2027-01-01 UTC a test-only comparison fitted two symmetric filters to generated response curves. In the revised run, fitting the more flexible model added 8.778 ms median paired CPU to the Python process. A separate Blood comparison of that filter on ten seconds of 96 kHz stereo S16 added 11.981 ms median paired CPU over an exact dry control. Both sides reached 13844 KiB peak RSS. Each included checking all samples and estimating peaks before and after. See `docs/specs/audio-quality/seating.md` for both 300-pair runs and the earlier longer tails. [The failures](audio/listening.md#equalization) leave both filters confined to the test.

## Synthetic speaker paths

On 2027-01-01 UTC the 4097-frame, 48 kHz six-channel split added 9.550 ms median paired CPU to the aligned control for a dense sequence. Elapsed p95 rose from 2.416 to 12.021 ms and maximum peak RSS from 3360 to 3412 KiB. Reporting the longer output contributes to the difference. The all-zero case printed identical byte counts and added 9.503 ms. See `docs/specs/audio-quality/bass.md` for the 270 measured pairs, the [signal limits](audio/listening.md#speakers) and the separate interpreter costs. No live budget was qualified.

## Generated echo comparison

On 2027-01-01 UTC two 300-pair runs compared aggregate reports for fixed synthetic signals. In the revised run, the 384257-frame adaptive trial at 48000 Hz added 23.874 ms median paired CPU to dry processing for a known path. Maximum peak RSS was 2484 KiB in both cases. Elapsed p95 rose from 12.872 to 37.159 ms and the longest trial took 58.193 ms. The [signal failures](audio/restoration.md#echo) preclude general speech or restoration claims. See `docs/specs/audio-quality/echo.md` for timing, controls and assumptions.

## Duplex service

The per-turn measurements in the source tree at `docs/specs/audio-quality/duplex.md` compare a linked control with a trial that checks the signal and mixer guard before and after each period submission. Both simulated boundaries accept one period at a time. Over 30 pairs per setting, median paired CPU increased by 0.629 to 4.9705 ms per simulated second. The 44100 Hz, 32-frame trial made a median of 6908 polls against 1383 in the control. Its pooled elapsed p99 increased from 9.192 to 15.018 µs. No data turn exceeded the nominal period, but that cannot establish actual deadline slack. This comparison does not choose a device setting or change native transfers.

## Review and startup

On 2027-01-01 UTC a linked test checked the generated dry plan and every sample after simulated configuration. Across 30 pairs with ten seconds of 96 kHz 24-bit stereo, this added 1.184 ms of median paired CPU. Median preparation CPU from configuration to the first attempted write rose from 0.283 to 3.703 ms. Maximum process peak memory went from 11508 to 11548 KiB. Both sides accepted identical bytes on 29768 attempted writes. See `docs/specs/audio-quality/dry-review.md` in the checkout for all 270 pairs including cancellation and failed close. File access after negotiation can stall. No live change or bounded startup time follows from this test.

A second 270 pairs compared two linked tests with that same dry check and an automated terminal reply. Adding a fresh challenge and a lifetime checked through drain increased paired median CPU by 1.150 ms on the ten-second 24-bit file. Elapsed p95 was 147.436 / 145.324 ms and maximum peak memory was 11544 / 11572 KiB. These are separate synthetic observations on 2027-01-01 UTC. They measure neither human response nor hardware delivery.

## File analysis cost

On 2027-01-01 UTC the serial analyzer `716196a7942e0a3c1c3ece664708ddb3ff7d3e0522abfd1ffe527095b430cce8` ran against validation control `9dc1c262f20e8ab191133d0b02b063502a53c5d9298d187fe3ec3d74a79f37fd`. Both use Blood 0.0.29, Clang 19.1.1, generic x86-64 and the same snapshot reader, size, bytes and cancellation checks. The control reports only the frame count and existing transfer-scale peak. The difference includes executable startup and output formatting. The prior CLI has no analyzer timing.

From the checkout, after `make test-analysis`, use the following commands with no host sound devices. The second comparison needs the preserved pre-change executable under the given name.

```sh
BLOOD_JOBS=2 python3 -B tests/analysis_cost.py --runs 30
python3 -B tests/benchmark.py --cpu --runs 30 --case status --case levels --case preview24 \
  --compare build/pre-q01-pM3oZOHh/ae7 --sha256 b43fba2acf845e061e8844cdfd3f47a54a9f7b5ced54c13e71534ec93a4abe4d
```

The i9-9900K host exposed 16 logical CPUs, kernel 7.0.0-56-generic and a powersave governor. One-minute load went from 11.61 to 11.57. Two warm-up pairs precede 30 alternating pairs per case. All summaries and inputs matched expectations. The fixture collected Linux VmHWM at exit. CPU is child user plus system time. Elapsed uses the monotonic clock. Times are milliseconds. Values are medians except nearest-rank p95 and maximum. Each pair of numbers shows validation then analysis. Δ is the median of paired CPU differences.

| Stereo case | CPU | Δ CPU | Elapsed | p95 elapsed | Maximum elapsed | Peak KiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Version only | 0.7075 / 0.8015 | +0.064 | 0.8268 / 0.9153 | 0.9088 / 1.0375 | 0.9995 / 1.0979 | 2472 / 2740 |
| 44100 S16 one frame | 0.7525 / 0.793 | +0.056 | 0.8702 / 0.9104 | 0.9199 / 0.9993 | 0.9298 / 1.0229 | 2540 / 2958 |
| 88200 S32 sparse 4097 frames | 0.806 / 0.915 | +0.103 | 0.9333 / 1.034 | 1.1159 / 1.1321 | 1.2157 / 1.1861 | 2572 / 3022 |
| 48000 S24 in 32 alternating one second | 1.302 / 1.9235 | +0.67 | 1.4666 / 2.0875 | 1.5853 / 2.5514 | 1.6175 / 2.9743 | 2916 / 3368 |
| 96000 S32 silence ten seconds | 11.0815 / 20.7565 | +9.2135 | 11.4098 / 21.2051 | 18.2041 / 34.2577 | 20.3943 / 39.2983 | 10056 / 10492 |
| 96000 S32 both rails ten seconds | 10.93 / 27.4615 | +15.1895 | 11.1999 / 27.7502 | 20.4082 / 52.0748 | 22.4257 / 71.1272 | 10072 / 10492 |

One snapshot uses at most 7,680,000 sample bytes with a 32,768-byte reader chunk. The analyzer adds two fixed accumulators and a bounded report. Peak RSS includes the loader, runtime, allocator and profiling fixture. Exact heap allocations and independent-host variation remain unmeasured. Thirty launches cannot characterize p99 or device deadlines. No worker, SIMD change or timing threshold follows.

In a separate comparison against `b43fba2a` all 30 pairs per simulated case matched. Median paired CPU changes were +0.024 ms for status, +0.0165 ms with levels and +1.0275 ms for the 24-bit preview. Preview CPU was lower in only one pair. Elapsed p95 changed from 2.7439 to 2.6088 ms, 2.2747 to 2.4477 ms and 11.6089 to 14.9056 ms respectively. An earlier analyzer build `2a64f894` also had a preview regression (+0.4385 ms paired CPU and a p95 change from 10.057 to 12.0877 ms). Shared load and executable differences limit attribution. No hardware access, calibration or end-to-end latency measurement occurred.

## Earlier fixture comparisons

On the Mint x86-64 host, build with `make test`. Run `python3 tests/benchmark.py` in an environment without `/dev/snd`. Add `--baseline build/review-e3b6c7a/ae7` for the matched comparison when the locally archived binary described in the checkout’s `docs/specs/review.md` is available. The script checks its SHA-256, proves fixture loading for each executable and refuses visible sound devices. The archive is outside the distribution.

Each case alternates launch order, uses a new subprocess and pseudo-terminal and captures output. Both builds use the same current simulated device with short transfers, Clang 19, Blood 0.0.29 and generic CPU settings. The earlier standalone measurements in the review used an older fixture. Compare only within each paired run. A first call for a workload follows the loader check and does not imply cold filesystem caches. The next two launches complete warm-up. The table covers the following 30 launches per executable, using nearest-rank p95 elapsed and medians elsewhere. Load is shared and uncontrolled. No sample clock runs. No time is a CI threshold.

## Bounded signal implementation, 2026-12-31 UTC

Recorded at executable `01253fb0095119c8ff939acddb96f4f9d44222e948aeccb2f641a29d15625bad`, before the prompt quoting and readiness changes. Base is `da62ed0008227a875ef2d93bd3c27a2d90441a85723268a0349ce7f13f976b79`. Times are milliseconds. CPU uses child resource deltas. Peak resident memory uses Linux VmHWM in KiB. Switches count voluntary and involuntary child context switches, a scheduling indicator that cannot measure hardware wakeups.

| Case | Build | First | Elapsed | p95 | CPU | Peak KiB | Switches |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Status | Base | 1.450 | 2.386 | 3.780 | 2.089 | 3288 | 2 |
| Status | Bounded | 1.400 | 2.378 | 4.147 | 2.054 | 3444 | 1.5 |
| Headphones preview | Base | 2.023 | 2.294 | 3.789 | 2.057 | 3212 | 1.5 |
| Headphones preview | Bounded | 1.765 | 2.418 | 3.685 | 2.125 | 3476 | 1 |
| Stereo | Base | 11.121 | 7.796 | 12.447 | 5.431 | 3708 | 3 |
| Stereo | Bounded | 12.800 | 11.046 | 15.515 | 8.212 | 3870 | 3.5 |
| Six channels | Base | 20.079 | 20.383 | 36.212 | 17.802 | 4624 | 4 |
| Six channels | Bounded | 25.694 | 24.967 | 35.068 | 22.617 | 3912 | 4 |
| Duplex | Base | 10.288 | 10.004 | 12.958 | 7.682 | 3714 | 3 |
| Duplex | Bounded | 12.075 | 12.221 | 17.213 | 9.879 | 3864 | 3 |

The simulated ALSA boundary takes thread CPU timestamps at final buffer readback, first transfer and first close. Preparation includes signal generation, remaining layout checks and guard acquisition. I/O includes interleaving, guard monitoring, capture peaks and completion handling. The instrumented sample calls measure the fixture's checking and copying inside I/O, including measurement overhead. The residual column also includes loop and clock costs. These intervals bound the generation and interleaving costs without attributing every cycle to either one. Columns have independent medians.

| Case | Build | Preparation | I/O | Fixture sample calls | Residual I/O | Calls |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Stereo | Base | 0.665 | 3.035 | 2.258 | 0.789 | 1299 |
| Stereo | Bounded | 0.856 | 4.997 | 2.655 | 2.405 | 1314 |
| Six channels | Base | 2.151 | 13.982 | 11.643 | 2.324 | 3893 |
| Six channels | Bounded | 1.537 | 18.748 | 11.973 | 6.816 | 3939 |
| Duplex | Base | 0.653 | 5.163 | 3.567 | 1.566 | 2598 |
| Duplex | Bounded | 1.012 | 6.231 | 3.311 | 2.950 | 2613 |

With six channels, median peak resident memory fell 15.4% and median preparation CPU fell 28.54%. Median total CPU increased 27.05% and elapsed time increased 22.49%. The revised executable also performs additional review and mixer checks. These figures provide no evidence of lower hardware latency.

At 48 kHz S16_LE with a 512-frame block, six-channel signal payload fell from 1,728,000 to 102,144 bytes. At 96 kHz S32_LE it is 396,288 bytes. The generator uses at most two half-second mono patterns and one block capped at 512 frames. The meter adds one stereo period. The maximum program snapshot is 7,680,000 bytes. Revalidation can hold two snapshots plus a 32,768-byte input chunk. The figures exclude runtime and allocator overhead. The regression tests hash the original 48 kHz S16_LE stereo and six-channel samples accepted by ALSA and independently check widths, fades, slot boundaries and signed file vectors.

## Readiness implementation, 2026-12-31 UTC

Executable `8e4af72731073de2dd1324dead5d9c858e09656f50458490dd27107166655761` and the same reviewed base ran in alternating order. This fixture caches its scenario argument, uses real eventfds, and counts polls and positive poll results. Both executables used this fixture. A positive result does not imply that the process actually slept. The two extra zero-time polls check for guard invalidation at the boundaries. The instrumented fixture deliberately limits reads and writes to 37 frames and makes the first attempt return EAGAIN. Real wakeups and queue sizes require an authorized hardware trial.

| Case | Build | First | Median | p95 | CPU | Peak KiB | Switches | Prep CPU | I/O CPU | Fixture CPU | Residual I/O | Calls | Polls / ready |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Status | Base | 1.443 | 1.280 | 1.423 | 1.156 | 3292 | 1 | — | — | — | — | 0 | 0 / 0 |
| Status | Ready | 1.378 | 1.303 | 1.474 | 1.178 | 3432 | 1 | — | — | — | — | 0 | 0 / 0 |
| Headphones preview | Base | 1.256 | 1.291 | 1.412 | 1.166 | 3204 | 1 | — | — | — | — | 0 | 0 / 0 |
| Headphones preview | Ready | 1.622 | 1.327 | 1.493 | 1.207 | 3484 | 1 | — | — | — | — | 0 | 0 / 0 |
| Stereo | Base | 6.569 | 6.704 | 7.363 | 4.354 | 3716 | 3 | 0.614 | 2.430 | 1.715 | 0.718 | 1299 | 0 / 0 |
| Stereo | Ready | 6.303 | 6.347 | 7.075 | 6.180 | 3806 | 1 | 0.820 | 3.706 | 1.725 | 1.983 | 1314 | 1318 / 1316 |
| Six channels | Base | 16.593 | 16.512 | 17.514 | 14.184 | 4628 | 3 | 1.985 | 10.833 | 8.714 | 2.126 | 3893 | 0 / 0 |
| Six channels | Ready | 18.445 | 17.699 | 19.191 | 17.533 | 3858 | 1 | 1.301 | 14.501 | 8.723 | 5.805 | 3939 | 3943 / 3941 |
| Duplex | Base | 8.199 | 8.327 | 8.957 | 6.025 | 3730 | 3 | 0.629 | 3.949 | 2.508 | 1.436 | 2598 | 0 / 0 |
| Duplex | Ready | 8.437 | 8.388 | 9.264 | 8.223 | 3796 | 1 | 0.983 | 5.390 | 2.520 | 2.878 | 2613 | 1318 / 1316 |

The bounded implementation again used less memory for six channels and more CPU overall. The fixture costs and additional safety checks remain significant. Retain exact frame counts, byte comparisons and fault checks as correctness gates. No smaller hardware buffer has qualified for sustained transfer.

## Loopback analysis, 2026-12-31 UTC

Synthetic calibration used a repeatable signed sequence and a 0 through 4800 frame window. An independent Python calculation with seed 4139 and uniform integer noise from −32 to 32 gave a maximum absolute noise-only score of 0.196. The clean marker scored 1.000, equal-amplitude additive noise scored 0.868 and double-amplitude noise scored 0.664. A 60-sample gap still scored 0.939. The CLI therefore requires positive normalized correlation of at least 0.80, no second absolute peak at or above 0.60, a score of at least 0.60 in each of eight subsections, no 16-frame silent gap within a marker, and at most one frame of lag spread. These are synthetic rejection criteria. Real analog bandwidth, polarity, noise and clock behavior still need validation.

Ten one-second simulated measurements per channel at each of 128/512, 64/256 and 32/128 frames returned all 48000 frames per direction with zero XRUNs. Every run recovered 96 frames. The supplied 12-frame fixture calibration produced 84 frames. The bounded-jitter test covered a 7 to 10 frame start bracket with raw observations of 96, 97 and 96 frames and adjusted interval 81 to 85 frames. Test-only left and right stimuli matched the independent 511-sample SHA-256 `80a0405872a805639c4a088a3108dcc2715c30cc4d77ab8922a90e9e0bb62024`. Noise, missing, clipped, discontinuous, ambiguous, drifting, inverted, interrupted and incomplete captures produced no delay estimate or recording. Memory holds 192000 bytes each for outgoing and observed samples, plus the capture period, descriptors and runtime. No hardware latency is inferred.

Matched subprocess recheck at `a5200101f77f7572aa71544fe414937a0ea4140106fbdd7aafa9cd2ddf9cd233`. Each cell gives reviewed base / new build, using the same units and method as above. The new measurement command has no old equivalent. These rows repeat the existing workloads only.

| Workload | First | Median | p95 | CPU | Peak KiB | Switches | Preparation CPU | I/O CPU | Fixture sample CPU |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Status | 1.352 / 1.353 | 1.502 / 1.469 | 1.706 / 1.786 | 1.321 / 1.310 | 3294 / 3452 | 1 / 1 | — | — | — |
| Route | 1.601 / 1.874 | 1.562 / 1.595 | 1.865 / 1.912 | 1.404 / 1.460 | 3220 / 3508 | 1 / 1 | — | — | — |
| Stereo | 7.435 / 6.626 | 8.535 / 8.774 | 9.897 / 10.518 | 5.949 / 8.578 | 3698 / 3826 | 4 / 2 | 0.807 / 1.222 | 3.439 / 4.907 | 2.481 / 2.256 |
| Six channels | 25.510 / 28.382 | 17.237 / 18.721 | 23.773 / 25.317 | 14.930 / 18.535 | 4638 / 3840 | 3 / 1 | 2.100 / 1.328 | 11.183 / 15.244 | 8.967 / 9.014 |
| Duplex | 8.822 / 8.950 | 8.660 / 8.882 | 9.787 / 10.595 | 6.343 / 8.667 | 3720 / 3820 | 3 / 1 | 0.641 / 1.007 | 4.103 / 5.685 | 2.606 / 2.666 |

Sample call and poll counts matched the preceding readiness run. The extra CPU cost remains. Review software and physical measurements together before recommending stream settings.

## Compact tone buffers and stream guards, 2027-01-01 UTC

Current CLI `af32d732ee1b51aaac8545d0d862d3cff6148d812c00795d3ccc4442bb5199e8` and the reviewed base `da62ed0008227a875ef2d93bd3c27a2d90441a85723268a0349ce7f13f976b79` used the same fixture and alternating order. Run `python3 -B tests/benchmark.py --baseline build/review-e3b6c7a/ae7` in the isolated checkout. Times are milliseconds. A zero in an instrumented PCM column for a read-only command means no measured PCM calls.

| Workload | Build | First | Median | p95 | CPU | Peak KiB | Switches | Prep CPU | I/O CPU | Fixture CPU | Residual I/O | Calls | Polls | Ready |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| status | Base | 1.734 | 1.736 | 2.964 | 1.561 | 3308 | 1 | 0.000 | 0.000 | 0.000 | 0.000 | 0 | 0 | 0 |
| status | Current | 1.682 | 1.851 | 2.963 | 1.666 | 3550 | 1 | 0.000 | 0.000 | 0.000 | 0.000 | 0 | 0 | 0 |
| route | Base | 1.751 | 1.877 | 2.874 | 1.704 | 3232 | 1 | 0.000 | 0.000 | 0.000 | 0.000 | 0 | 0 | 0 |
| route | Current | 1.742 | 2.005 | 2.978 | 1.848 | 3668 | 1 | 0.000 | 0.000 | 0.000 | 0.000 | 0 | 0 | 0 |
| stereo | Base | 7.219 | 7.074 | 7.720 | 4.738 | 3750 | 3 | 0.629 | 2.514 | 1.773 | 0.743 | 1299 | 0 | 0 |
| stereo | Current | 7.151 | 6.807 | 8.456 | 6.608 | 3924 | 1 | 0.517 | 3.772 | 1.783 | 1.988 | 1314 | 1318 | 1316 |
| 5.1 | Base | 17.992 | 17.728 | 20.488 | 15.407 | 4680 | 3 | 2.043 | 11.670 | 9.455 | 2.244 | 3893 | 0 | 0 |
| 5.1 | Current | 20.081 | 19.106 | 21.076 | 18.883 | 3944 | 1 | 1.057 | 15.349 | 9.316 | 6.027 | 3939 | 3943 | 3941 |
| duplex | Base | 9.234 | 9.008 | 11.081 | 6.650 | 3728 | 3 | 0.640 | 4.219 | 2.707 | 1.513 | 2598 | 0 | 0 |
| duplex | Current | 9.361 | 9.823 | 11.980 | 9.612 | 3932 | 1 | 1.055 | 5.895 | 2.733 | 3.166 | 2613 | 1318 | 1316 |

Six-channel median peak RSS fell 15.73% and measured preparation CPU fell 48.26% relative to the reviewed base. Median total CPU rose 22.56% and elapsed time rose 7.77%. The current build checks more device and control state, polls for errors and invalidation and services thousands of forced 37-frame transfers. These timings cannot isolate each change, predict hardware wakeups or establish an improvement in latency. In particular the stereo and duplex CPU costs remain higher. Retain readiness, cancellation and readback checks.

The signal buffer holds the rounded attack and release, plus at most `rate / gcd(rate, frequency)` samples from the steady part, capped at its duration. Silence needs no sample storage. Each slot reuses the interleaving block and retains its unwritten tail. Both output formats use the original absolute phase on release. At a 512-frame block the standard six-channel test uses the following payloads, excluding descriptors, container and runtime overhead.

| Rate (Hz) | S16_LE bytes | S32_LE bytes |
| ---: | ---: | ---: |
| 44100 | 20256 | 40512 |
| 48000 | 17136 | 34272 |
| 88200 | 29958 | 59916 |
| 96000 | 28128 | 56256 |

The earlier standard tests used 102,144 bytes at 48 kHz S16 and 396,288 at 96 kHz S32. The configurable isolated speaker test has a different bound. A frequency without a full repetition during the plateau can require the entire active 300 ms. Enumerating 20 through 1000 Hz at the four supported rates bounds a six-channel S32 isolated test at 127,488 bytes with the same block size.

Before changing the templates, executable `52c34769902f34563416596837e84acc36723e16b5f9b7c7ae112626727dc6fe` produced 56 SHA-256 digests at the simulated ALSA write boundary. All 56 matched the current CLI. The set comprises the standard six-slot test and isolated LFE at 20, 80, 257, 500, 997 and 1000 Hz, each at all four rates and both widths. No XRUN or missing tail occurred. Regression tests retain the original stereo and six-channel S16 hashes, four isolated vectors, size checks, phase and envelope checks and separate injected XRUN cases. A first manual collection attempt reused a filename, which the fixture correctly refused to overwrite. Every successful collection used a distinct temporary destination per stream.

## CPU review on 2027-01-01 UTC

For the current CLI, the largest repeatable savings were in marker analysis and reviewing long stereo files. Short status and route operations showed mixed results. The single measurement became slower with a worker pool. Keep the stream and its cleanup on one execution path.

### Reproduce the comparison

Run from the checkout with no visible `/dev/snd`. The two comparison executables are local historical inputs. The source distribution contains no saved binaries. Without either input, use the second and last commands after the build. Never use an untrusted comparison executable.

```sh
BLOOD_JOBS=2 make test
python3 -B tests/benchmark.py --cpu --runs 30
python3 -B tests/benchmark.py --cpu --runs 30 --compare build/cpu-af32d732/ae7 --sha256 af32d732ee1b51aaac8545d0d862d3cff6148d812c00795d3ccc4442bb5199e8
python3 -B tests/benchmark.py --baseline build/review-e3b6c7a/ae7
BLOOD_JOBS=2 python3 -B tests/analysis_workers.py --runs 40
```

The first comparison pairs development build `af32d732ee1b51aaac8545d0d862d3cff6148d812c00795d3ccc4442bb5199e8` with `b43fba2acf845e061e8844cdfd3f47a54a9f7b5ced54c13e71534ec93a4abe4d`. Both used Blood 0.0.29, Clang 19, the generic CPU target and identical fixtures. The script verifies the comparison digest before execution. It checks output, control operations, the order of transfer completion and recorded-file digests. File playback has separate runs to check the exact accepted bytes. A failed read, write, XRUN, extra mixer change or data mismatch stops the run.

Each row uses two warm-up pairs then 30 measured pairs in alternating order. CPU is user plus system time of the whole child. Δ is the median of individual paired changes, which can differ from the difference between column medians. Wins count pairs with lower CPU. The two p95 columns are elapsed milliseconds. Memory is the median peak resident set in KiB. The measurements include startup, the synthetic device and, where applicable, file I/O and sync. The audio clock is simulated. Host contention affects both CPU and elapsed results. A timing difference by itself is insufficient to set a new default.

Short transfers accept up to 37 frames after an initial EAGAIN. Period transfers accept up to 128. The marker cases accept up to 31 capture frames per call. Ordinary, scaled and sparse markers exercise distinct inputs. The meter and recording cases process 960000 stereo frames at 96 kHz. Unsuffixed capture uses S32_LE. The suffix 16 uses S16_LE. The program cases play ten seconds of signed 16-bit, 24-bit in 32 or 32-bit material. The restore case temporarily selects headphones on the simulated card.

| Workload | Reads or writes | Before CPU ms | After CPU ms | Δ ms | Wins | Before p95 | After p95 | Before KiB | After KiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| status | none | 1.8715 | 1.7075 | -0.0145 | 15 | 3.5785 | 3.3396 | 3542 | 3552 |
| levels | none | 1.853 | 1.774 | 0.017 | 14 | 3.1441 | 3.4369 | 3540 | 3552 |
| route | none | 2.0735 | 2.2785 | 0.0895 | 12 | 3.0601 | 3.2163 | 3672 | 3678 |
| restore | none | 3.1425 | 3.0075 | -0.0495 | 17 | 4.5257 | 4.2124 | 3660 | 3674 |
| stereo | short | 6.123 | 6.1625 | 0.0825 | 13 | 10.5376 | 10.5423 | 3926 | 3928 |
| stereo | period | 4.519 | 4.666 | 0.102 | 12 | 5.7319 | 6.3279 | 3914 | 3928 |
| 5.1 | short | 16.356 | 16.402 | -0.376 | 19 | 19.6807 | 24.2478 | 3954 | 3960 |
| 5.1 | period | 18.4835 | 17.2535 | -0.3985 | 21 | 20.5442 | 20.9958 | 3948 | 3964 |
| duplex | short | 7.0965 | 6.8795 | -0.3695 | 21 | 10.8443 | 12.6148 | 3942 | 3946 |
| duplex | period | 5.988 | 5.672 | -0.393 | 24 | 7.4128 | 7.3984 | 3942 | 3964 |
| meter | short | 40.7965 | 34.7135 | -5.708 | 28 | 63.6207 | 52.9453 | 3880 | 3886 |
| meter | period | 23.923 | 17.8445 | -6.0505 | 29 | 38.3402 | 27.1568 | 3848 | 3872 |
| record | short | 71.78 | 55.61 | -10.012 | 25 | 422.0549 | 469.0638 | 11418 | 11460 |
| record | period | 34.016 | 28.0215 | -6.3905 | 25 | 356.1958 | 324.6372 | 11448 | 11438 |
| meter16 | short | 40.3075 | 35.609 | -4.555 | 27 | 58.5712 | 50.7696 | 3874 | 3868 |
| meter16 | period | 21.1215 | 16.182 | -4.5685 | 29 | 26.5365 | 20.4592 | 3886 | 3868 |
| record16 | short | 44.216 | 40.9325 | -5.411 | 26 | 309.3754 | 323.4671 | 7674 | 7696 |
| record16 | period | 22.746 | 17.4645 | -5.507 | 30 | 137.0103 | 132.4395 | 7670 | 7680 |
| preview24 | none | 12.986 | 9.473 | -3.384 | 30 | 15.7222 | 10.9425 | 11332 | 11334 |
| program16 | short | 39.693 | 35.645 | -3.745 | 29 | 44.6792 | 39.7683 | 11430 | 7682 |
| program16 | period | 21.0565 | 17.5585 | -3.5295 | 30 | 22.2643 | 19.3754 | 11418 | 7684 |
| program24 | short | 52.5035 | 41.4655 | -11.365 | 30 | 65.9491 | 55.612 | 18932 | 11448 |
| program24 | period | 33.0365 | 21.746 | -11.1335 | 30 | 37.2817 | 24.2228 | 18956 | 11450 |
| program32 | short | 48.2575 | 39.057 | -9.6505 | 29 | 63.7701 | 46.8178 | 18940 | 11450 |
| program32 | period | 31.05 | 21.5495 | -9.3505 | 30 | 53.0635 | 32.6245 | 18936 | 11466 |
| marker | marker | 29.878 | 13.5915 | -16.437 | 30 | 36.1602 | 19.8713 | 4322 | 4262 |
| scaled | marker | 29.6905 | 12.6565 | -16.549 | 30 | 33.5869 | 15.1597 | 4340 | 4264 |
| sparse | marker | 27.8755 | 11.26 | -16.5925 | 30 | 33.0718 | 13.3691 | 4320 | 4238 |

All 840 measured pairs agreed on the checked behavior. The sample-call, poll and ready counts matched between executables within each workload. The CPU mode reads thread clocks at phase boundaries, avoiding the two extra clock calls per sample operation in the older instrumented test. Host performance counters were unavailable to this account. These measurements do not estimate hardware cycles, energy, latency or dropout probability.

### Where the work changed

* **Mixer reads.** `src/mixer.blood` checks access and owner in the fresh information query and rebinds the full key before each enum label. Simulated control metadata queries went from 386 to 328 on restore and 290 to 250 during stereo playback. The small end-to-end CPU changes do not show a consistent speedup for these commands.
* **File review.** `program_file` in `src/samples.blood` compares the second read against the immutable first snapshot in chunks of up to 4096 frames. The maximum wide payload plus one chunk fell from 15,392,768 to 7,712,768 bytes. The 24-bit full-period workload used 39.60% less peak resident memory. A substituted last sample still invalidates the review even with unchanged timestamps and peak.
* **Capture.** ALSA fills either one period for metering or the reserved private recording buffer. Only accepted frames advance the file offset. Portable vectors accumulate left and right counts and signed extrema in groups of four stereo frames. Each read handles its own tail. Widening precedes the absolute value of the most negative sample. A separate 30-pair comparison against the preceding typed-buffer implementation (`70b9cb4e59d8dbc259e6c2ab01bfddeb14695ed86ad630a6ebbcb405c884b424`) gave a paired change of −9.439 ms for 16-bit full periods and −3.917 ms for 32-bit short recordings. The latter won only 17 of 30 pairs.
* **Delay analysis.** `estimate_marker` in `src/marker.blood` keeps only the selected channel for analysis (96000 bytes), checks both for clipping, reuses overlapping window energy and computes exact integer dot products before normalization. For the ordinary marker, CPU after first close fell from 16.1837 to 0.5186 ms. Total CPU fell 54.51%. The latter includes transfer and process overhead.
* **Readiness.** A previously fixed millisecond pause could exceed a two-period buffer. The revised clock and wait use fractional deadlines when needed. See [transfer checks](testing.md#live-operations). Safety checks and polling remain enabled even where they add CPU time.

The 511-tap marker has magnitude 32. The worst absolute integer dot sum is 535822336. For a 256-tap prefix dot product `p`, remaining capture energy `T` and full energy `E`, Cauchy–Schwarz bounds the squared tail dot product by `255 × 1024 × T`. A second application bounds the full squared dot product by `(8/7) × (7p² + 255 × 1024 × T)`. Skipping only if the parenthesized quantity is strictly less than `320 × 511 × E` leaves skipped absolute scores below `sqrt(5/14)`, under the 0.60 ambiguity threshold. Zero energy is handled directly. Against the earlier complete vector dot product (`ae082c582a935406b5c59f0e169460e8f264d4fc3f389d112c74a70e2ab1eead`), 60 pairs reduced median CPU after first close from 1.0423 to 0.5544 ms for the ordinary marker, 1.0409 to 0.5928 for scaled and 1.2418 to 0.2934 for sparse. The command used `--cpu --runs 60 --case marker --case scaled --case sparse` with the matching `--compare` and `--sha256`.

### When workers help

The disposable `analysis_workers.py` build uses the production estimator with either serial dispatch or the Blood task pool. It has no ALSA imports. Each set contains three independently delayed markers surrounded by silence. The ordered results must be exactly 0, 96 and 4800 frames. These are intentionally different test offsets, unsuitable for reporting a single hardware delay. This input is favorable to zero-energy skipping. Each row uses 40 pairs after warm-up, including startup and shutdown.

| Sets | Serial wall ms | Pool wall ms | Serial CPU ms | Pool CPU ms | Pool wall wins | Pool CPU wins |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 0.7726 | 1.2178 | 0.647 | 1.5255 | 0 | 0 |
| 32 | 3.6737 | 2.0168 | 3.5005 | 7.455 | 40 | 0 |

Only a batch reduced elapsed time, with extra CPU and context switches. No fixed thread count, extension set or processor model is assumed. An optional offline batch path would need its own latency, CPU and output checks. The production CLI uses no worker pool.

### Bounded batches

On 2027-01-01 UTC a second trial limited each dispatch to four synthetic markers and tested partial groups, changed input, missing capacity and interruption. In 360 pairs, all ten pooled workloads cost more total CPU than their matched serial controls. At four active jobs, 32 sparse sets added 1.869 ms median paired CPU. Elapsed p95 fell from 4.438 to 3.246 ms while group p99 rose from 162.3 to 506.7 µs. Maximum peak RSS rose from 3156 to 3484 KiB. An isolated trace found five new threads for that job limit and zero in either serial fallback. Use `BLOOD_JOBS=2 python3 -B tests/batches.py --runs 30` after the offline fixture build. The source record `docs/specs/audio-quality/batches.md` gives the negative controls, clock limits, dense cases and the separate stack mapping observations. No worker change was made to the CLI.

### Cost relative to the original review

The separate instrumented run used the reviewed `da62ed00` executable identified above, earlier than the CPU comparison build. These two programs perform different amounts of validation. Here the per-call clocks remain enabled in both, on the same simulated boundary. Columns are milliseconds except memory, context switches and counts.

| Case | Build | First | Median | p95 | CPU | Peak KiB | Switches | Prep | I/O | Fixture | Other I/O | Calls | Polls | Ready |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| status | base | 1.396 | 1.300 | 1.520 | 1.178 | 3300 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| status | current | 1.351 | 1.355 | 1.549 | 1.232 | 3552 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| route | base | 1.641 | 1.607 | 2.256 | 1.489 | 3238 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| route | current | 2.056 | 1.711 | 2.083 | 1.579 | 3686 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| stereo | base | 6.671 | 6.860 | 7.999 | 4.564 | 3738 | 3 | 0.621 | 2.548 | 1.818 | 0.730 | 1299 | 0 | 0 |
| stereo | current | 6.329 | 6.492 | 6.902 | 6.324 | 3940 | 1 | 0.477 | 3.752 | 1.848 | 1.905 | 1314 | 1318 | 1316 |
| 5.1 | base | 17.755 | 17.824 | 18.338 | 15.499 | 4674 | 3 | 2.008 | 11.998 | 9.854 | 2.150 | 3893 | 0 | 0 |
| 5.1 | current | 18.839 | 18.870 | 20.051 | 18.700 | 3966 | 1 | 0.891 | 15.583 | 9.836 | 5.701 | 3939 | 3943 | 3941 |
| duplex | base | 8.817 | 8.642 | 9.416 | 6.332 | 3742 | 3 | 0.626 | 4.263 | 2.814 | 1.448 | 2598 | 0 | 0 |
| duplex | current | 9.042 | 8.970 | 9.138 | 8.777 | 3972 | 1 | 0.855 | 5.629 | 2.834 | 2.783 | 2613 | 1318 | 1316 |

Compared with that original review, six-channel peak resident memory fell 15.15% and preparation CPU fell 55.63%. Total CPU rose 20.65% for 5.1, 38.56% for stereo and 38.61% for duplex. The newer checks, event polling, handling of forced short transfers and fixture costs all contribute. No physical buffer size or signal-quality claim follows from this benchmark.
