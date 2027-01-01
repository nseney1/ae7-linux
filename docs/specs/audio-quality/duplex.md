# Duplex turns and queue bounds

## What the fixture can tell us

On 2027-01-01 UTC the [one-period experiment](evidence.md#one-period-trial) gained additional linked tests. Both executables use simulated ALSA boundaries, one owner and the same real readiness and cancellation code. Only the trial changes the transfer loop in a temporary tree. The shipped CLI still permits larger playback submissions. The trial grants no permission for an open, transfer, gain change, recording, playback or other action on a device.

[ALSA PCM](https://www.alsa-project.org/alsa-doc/alsa-lib/pcm.html) distinguishes available frames, state and delay. The [kernel timing guide](https://docs.kernel.org/sound/designs/timestamping.html) separates application, DMA, link and analog timing, including possible extra delay. Both references were checked on 2027-01-01 UTC as interface documentation. They do not establish this card's downstream delay or a bound on when a particular sound stops. No example code, media or driver material was imported.

A simulated transfer starts empty on playback, exclusive to this owner. Let B be the negotiated ring capacity in frames, A cumulative frames accepted at the playback boundary and P the negotiated period. Before drop, playback may have 0 through min(A,B) frames in its ring and active capture 0 through B. The fixture has no position measurement. A stop racing a submission can still encounter **one** already started request of up to P frames. Its known return is included in cumulative A. Do not add P again or give a duration guarantee. The trial prints these bounds and unknown downstream delay independently of both cumulative counts. No later peer operation or drain may start once the stop is observed.

## Behavioral checks

Use an ordinary account in a device-free environment. The scripts reject a visible sound device directory. No test sends the test response to a host executable.

```sh
test ! -e /dev/snd && test "$(id -u)" -ne 0
export BLOOD_JOBS=2
make build/version.blood build/pcm.so build/sound.so build/ae7-receiver-test
python3 -B tests/period.py -v
python3 -B tests/pcm.py
python3 -B tests/quality_cost.py --test
python3 -B tests/period_cost.py --runs 30
```

The [tests](../../../tests/period.py) first failed eight stop cases because cumulative counts alone did not describe a queue. The trial now distinguishes a zero transfer, EAGAIN, a partial acceptance, a peer read, final submission, pending drain and mixer invalidation. Four later stops initially completed as successes and eight readiness cases had no record of offers. The [simulator](../../../tests/pcm.c) now injects a late event at B+P, or withholds one of two ready directions for three of every four waits while both are armed. The peer must advance without waiting for the other direction. Separate stalled directions still time out. All skewed completions matched control bytes, both frame totals and capture peaks. This exercises uneven service without modelling two drifting physical clocks.

| Hz and format | P / B | Stop inside a write | Accepted playback / capture | Possible frames in each ring | Final partial period on completion |
| --- | ---: | --- | ---: | ---: | ---: |
| 44100 S16 | 32 / 128 | mixer guard | 160 / 128 | 0–128 | 4 |
| 48000 S32 | 43 / 129 | signal | 172 / 129 | 0–129 | 12 |
| 88200 S16 | 128 / 512 | mixer guard | 640 / 512 | 0–512 | 8 |
| 96000 S32 | 512 / 1024 | signal | 1536 / 1024 | 0–1024 | 256 |

## Timing method

The first subprocess test found no timing command. The control then completed in 1724 calls at 44100 Hz while the [paired runner](../../../tests/period_cost.py) required 2758. A willing boundary accepted 128 frames of playback at once. Comparing two entire repetitive lists exceeded the initial 360-second test timeout. Checking the count first and reporting a single offending turn exposed the mismatch directly. The two measurement modes now accept at most P per ready direction, checking the sequence separately before timing. This holds service constant for the cost comparison. The separate full-buffer, short, EAGAIN and cancellation cases remain necessary. No acceptance test depends on measured time.

* Compare the linked native loop with the temporary one-period loop, generic x86-64, two warm-up pairs and 30 fresh paired processes per setting per mode, alternating order. All transfers cover one second of synthetic stereo. Validate the final short calls, playback bytes, independent capture peaks, total calls and termination. Include initial warmups in the private log separately. No cold-cache assumption.
* `paced` denotes equal acceptance per turn, with **no real-time pacing**. `timed` also samples CLOCK_MONOTONIC and CLOCK_THREAD_CPUTIME_ID at positive-timeout wait entries through the first close. Each data turn covers a readiness wait, guard and clock checks, block generation when needed, two calls and simulated I/O. The last also starts playback drain and stops capture. Following intervals belong to drain. The 4096-entry diagnostic array is bounded. Process time includes startup, terminal, fixture work, accepted byte file, trace output and cleanup. Neither profile runs the attempt logger's stop injections.
* Compare within this run. Each paired process delta is trial minus control for the same mode, or timed minus paced for instrumentation. Use the median, median absolute deviation and order statistics 10 and 21 of 30 differences as a descriptive interval. For independent, exchangeable continuous observations the binomial median coverage would be about 95.72%. System load can correlate launches. Count all turns, report nearest ranks, and also compare p99 within each session. Repeated turns are correlated.
* Report every elapsed or thread interval strictly greater than P/F as an arithmetic overrun. Actual available slack, hardware deadline misses, XRUN rate and audible latency remain unknown. For any future claim of cheaper execution require equal bytes and guard behavior, no additional overruns and no positive upper bound on changes in CPU, p99 and peak memory. These loops already differ in stop behavior. This run only estimates the price of the additional guards under the two controls and cannot select a production change.

## Run on 2027-01-01 UTC

The run used the tree based on `b2645097ba73c879409cd93da4cc5b3a53e2140e` with [input digest](../progress.md#inputs-and-offline-verification) `f8b44b71fc7a202f0b5525a9795037c1810b2cf5d67fbea0313411f215a9e15d`, before adding the native observation option. Blood 0.0.29 and Clang 19.1.1 built the linked pair on the i9-9900K, 16 logical CPUs, kernel 7.0.0-56-generic with the powersave governor. No process CPU or address-space limit was set. The one-minute load changed from 8.38 to 9.07 over 04:14:16–04:14:50 UTC, including compilation. An earlier failing test reached its timeout at 04:14:29 during this overall interval. Per-child start times were not recorded. No attempt was made to isolate the scheduler. All hashes below are SHA-256.

| Artifact | Digest |
| --- | --- |
| Boundary library built by Make | `fb35e4d4d729c857991fd852b56e0d785a7ef13288ea0ea803a87b21580c592f` |
| Linked control | `f9cd36e46f61e593e582b48115a3624721d1bcd053f41709f81dd00f7ff7e96b` |
| Linked trial | `4b2c52c7827419facc6a830e3a44d8ab71a133e1b44eb5eb43b1d9a431206644` |
| Local observations in `build/duplex-turns-e2ab9043-4a25-418a-a6f1-724f1034dc47.json` | `31804611feb0984f1405f4ee27de36d7be953e3a3a4e26d25d810381604b339a` |
| Accepted 44100 Hz bytes | `2c5530d265c977199b80ff488dc6ebf3e8a89664269d6ba7525d798a55e941d8` |
| Accepted 48000 Hz bytes | `1b2904948e1471b8497e3a213871ef75f30e72ad497f4497cfad55b01fc49e20` |
| Accepted 88200 Hz bytes | `6919d7e6e805dc9526bcd183387d60a37d2da09e3cabff21d022d17d300e3552` |
| Accepted 96000 Hz bytes | `705f6201b8584f902c967b0b895eafcc6cdc79a3bedc6cbeb7b15c2b3cd53f15` |

### Time per data turn

Each row gives measured turns across 30 sessions followed by p50, p95, p99 and maximum in microseconds. The final two columns are medians across sessions in the same units. Drain totals include everything between the next wait after the last data turn and the first close. The nominal column gives P/F in microseconds.

| Hz | Loop | Turns | Nominal | Elapsed distribution | Thread CPU distribution | Last turn | Drain |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 44100 | control | 41370 | 725.624 | 3.837 / 6.218 / 9.192 / 57.498 | 3.837 / 6.212 / 9.167 / 57.117 | 27.2165 | 150.792 |
| 44100 | trial | 41370 | 725.624 | 7.32 / 11.351 / 15.018 / 181.763 | 7.321 / 11.355 / 14.95 / 113.66 | 36.031 | 155.9345 |
| 48000 | control | 33510 | 895.833 | 3.975 / 6.124 / 8.645 / 97.412 | 3.975 / 6.123 / 8.639 / 97.413 | 25.359 | 140.838 |
| 48000 | trial | 33510 | 895.833 | 7.408 / 10.03 / 13.283 / 96.398 | 7.409 / 10.036 / 13.303 / 96.396 | 33.4265 | 151.7765 |
| 88200 | control | 20700 | 1451.247 | 5.056 / 7.888 / 11.764 / 45.599 | 5.056 / 7.89 / 11.713 / 45.31 | 24.246 | 137.6405 |
| 88200 | trial | 20700 | 1451.247 | 8.455 / 13.243 / 18.361 / 71.352 | 8.455 / 13.252 / 18.349 / 71.352 | 32.427 | 144.4595 |
| 96000 | control | 5640 | 5333.333 | 13.806 / 22.705 / 32.826 / 82.745 | 13.805 / 22.612 / 31.017 / 82.746 | 30.0745 | 152.996 |
| 96000 | trial | 5640 | 5333.333 | 16.949 / 26.279 / 38.225 / 80.225 | 16.951 / 26.293 / 38.209 / 69.856 | 37.0635 | 158.6515 |

### Variation across sessions

Each entry gives the paired median change and the interval described above. Process columns are for the timed runs. Elapsed p99 is computed inside each session before taking paired differences.

| Hz | Δ process CPU ms | Δ elapsed ms | Δ p99 µs | Δ peak KiB |
| ---: | ---: | ---: | ---: | ---: |
| 44100 | 4.9705 (4.866 to 5.513) | 5.0038 (4.8968 to 5.5505) | 5.043 (4.508 to 6.036) | 6 (-32 to 28) |
| 48000 | 3.99 (3.803 to 4.129) | 4.0043 (3.8204 to 4.1451) | 4.423 (4.014 to 5.029) | 8 (-4 to 40) |
| 88200 | 2.4445 (2.333 to 2.656) | 2.4956 (2.3429 to 2.6401) | 5.4865 (4.573 to 7.108) | -2 (-24 to 12) |
| 96000 | 0.629 (0.39 to 0.77) | 0.627 (0.3683 to 0.7539) | 4.6185 (-1.386 to 8.153) | 0 (-28 to 24) |

### Process medians

Each pair gives control / trial in milliseconds except memory in KiB. CPU includes user and system. MAD is the median absolute deviation of CPU. The clock column gives the median within-pair change in process CPU when recording turn times and emitting the trace. The other columns use timed runs.

| Hz | CPU | MAD | Elapsed | Elapsed p95 | Max elapsed | Peak KiB | Max KiB | Δ clock CPU |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 44100 | 8.411 / 13.536 | 0.2415 / 0.5915 | 8.7207 / 13.8743 | 12.163 / 18.6961 | 14.1931 / 22.2194 | 3918 / 3936 | 4000 / 4000 | 0.8405 / 0.8865 |
| 48000 | 7.448 / 11.469 | 0.077 / 0.1625 | 7.6999 / 11.7237 | 8.2328 / 12.1686 | 9.1252 / 12.4675 | 3904 / 3912 | 3996 / 4024 | 0.7365 / 0.744 |
| 88200 | 6.5375 / 8.963 | 0.12 / 0.155 | 6.7981 / 9.1978 | 7.5691 / 11.1425 | 7.8078 / 12.0865 | 3896 / 3890 | 3984 / 4032 | 0.5165 / 0.473 |
| 96000 | 5.355 / 5.896 | 0.3095 / 0.1875 | 5.62 / 6.177 | 6.6519 / 7.267 | 8.0708 / 8.007 | 3908 / 3910 | 3988 / 3992 | 0.1435 / 0.081 |

No data turn exceeded P/F on either clock across 202440 measurements. The largest elapsed turn was 181.763 µs. Each run had two further intervals after the final data turn. These simulated results cannot bound an actual device queue, a stall on a different host or the time to silence.

Even without the turn clocks, median paired process CPU rose by 4.941, 4.0005, 2.419 and 0.6255 ms in table order. In the timed 44100 Hz case the median poll count rose from 1383 to 6908. Median time inside the sample fixture changed from about 2.22 to 2.26 ms of thread CPU. The 98304-byte trace array resides in the test boundary only. The private report includes warmups, per-process faults, context switches, preparation, loop and sample clocks. Precise heap traffic and the cause of individual stalls remain unknown. Retain the simulated correction as a test. Do not make a live or portable cost claim.
