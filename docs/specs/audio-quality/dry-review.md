# Binding a generated dry plan to simulated playback

**2027-01-01 UTC, Q16, based on `0abf61955af265b80dce42aca9d29a9287594cef`.** This is a disposable linked test, with no host audio access and no production command. It extends the [one-period simulation](duplex.md), reuses the [typed dry plan](../../../tests/render.blood.in) and exercises the existing review, endpoint, negotiation, subscription, transfer and cleanup code. The packaged CLI does not read a plan alongside PCM. All responses to confirmation here are sent to test doubles in a temporary tree. No live authority, installation or native credit follows.

## Behavior

The first [test](../../../tests/authority.py) changed the generated plan from explicit bypass to empty during confirmation. The existing one-period trial returned 0. Both plans describe identity, so byte comparison alone could not detect the change. The [builder](../../../tests/authority_build.py) now inserts a [dry binding](../../../tests/authority.blood.in) in a temporary copy of the reader's caller. Both control and trial link [PCM](../../../tests/pcm.c) and [control](../../../tests/sound.c) doubles through the [existing build check](../../../tests/build_receiver.py). Each substitution must match once. The test refuses a visible `/dev/snd` or a root account.

1. Accept at most 1024 bytes of UTF-8 from a stable regular file with a no-follow open. Keep the graph bytes, descriptor identity, required reported precision and description. Require the declared source format, rate and frame count, FL then FR, aligned extent, linked playback only and either no nodes or a single bypass from source. Do not accept a processed path, saved review or redirected confirmation.
2. Show the plan and precision with the existing review including the requested period, buffer, native source and endpoint. Recheck graph and input after the response before opening the simulated stream. A changed graph and a new inode holding identical bytes both failed. A changed source, missing plan, final symlink, malformed text, duplicate field, unexpected field, unknown node or changed layout also failed without a stream.
3. Require a known stereo map in order, standard subformat and the expected significant bits. The S24 source uses 32-bit storage with sign-extended source words shifted left eight bits at the simulated boundary. An S32 source needs 32 reported bits for this test. The default 24 reported bits in the S32 container fail that case. Keep the raw reported values distinct from measured precision.
4. Retain one owner. Check the map, controls and endpoint again under subscription. Before data, check cancellation and mixer events, re-read the entire source against the immutable snapshot with cancellation checks per chunk, then verify the graph and check both guards again. Use only the frozen samples after this point. No file monitoring, reopening or allocation is added to the sample loop. Subsequent edits do not alter accepted bytes. This cannot detect edits after the last comparison or promise continuous revocation by editing a file.
5. Demand identical accepted words through a short final block at all four rates and three widths. One generated sequence repeats signed minimum, signed maximum, −1 and 0. Check each input and accepted byte, including a partial last frame pair in the pattern. An initial EAGAIN advances no sample. With a 43-frame limit some writes accept 37, and final requests end on the actual frame count. No mixer write, recording, additional stream or replay is allowed.

The first build lacked equality for the whole binding. The first positive cases failed on the old fixture's unknown map. The new dry fixture supplies a defined map and explicitly tests missing, swapped and changed maps. Before adding the late OS faults, an expected refusal after configuration returned 0. The boundary now changes LF to TAB at the end of the plan or one low bit of the final right sample only in the read after simulated configuration. Neither changes the metadata, graph behavior or peak. Both stop with zero accepted samples and one close. The input remains unchanged.

## Revocation and cleanup

For cancellation just before the first submission, during the initial EAGAIN, the first full or partial write, a late write, the final write and drain, compare the exact accepted prefix, total request count, drop and single close. An event on the guarded mixer descriptor during the first or a late write also stops submission. These are generated samples at 48 kHz with a period of 43 and capacity of 129 frames.

| Stop observed | Accepted playback frames | Possible playback ring before stop |
| --- | ---: | ---: |
| Before data or on EAGAIN | 0 | 0 |
| First partial write | 37 | 0–37 |
| First full write or guard change | 43 | 0–43 |
| Late write or late guard change | 172 | 0–129 |
| Final write or during drain | 48000 | 0–129 |

Capture is absent. Revocation can race one request. No new drain starts after it is observed. Downstream delay and actual queue positions remain unknown. A lost endpoint, XRUN, suspension and no-progress timeout failed without subsequent data. Failure to close after complete delivery did not initiate a second transfer. A combined-fault test first completed successfully because the boundary lacked this fault. With simultaneous SIGINT and failures on drop, PCM close and writable control close, the first 43 frames were already accepted. The diagnostic retained the cancellation, count, queue bounds and all three errors in order. No route change needed rollback. The native rollback and recovery tests remain separate.

## Matched costs

```sh
test ! -e /dev/snd && test "$(id -u)" -ne 0
export BLOOD_JOBS=2
make build/version.blood build/pcm.so build/sound.so
python3 -B tests/authority.py -f
python3 -B tests/quality_cost.py --test
python3 -B tests/period.py -f
python3 -B tests/pcm.py -f
python3 -B tests/authority_cost.py --runs 30
```

The [cost runner](../../../tests/authority_cost.py) initially did not exist. Compare the one-period control with the same build plus graph binding. Use two warm-up pairs and 30 alternating pairs per setting. Include the pseudo-terminal, extra review text, child startup, file checks, accepted sample copy, simulated stream and teardown. Use a separate profile pass with fixture clocks in place of per-attempt logging. That pass cannot replace the behavioral tests for cancellation inside a write. Validate every byte, expected sample-call count, single open, closure, control actions and failure reason. Clock times are observations, never test assertions.

Process times are ms. CPU includes child user and system time. Entries give control / trial medians with the median paired change and the median absolute deviation of each arm. Use nearest-rank elapsed p95 and the largest observed elapsed and process peak memory. Warm-ups are separate.

| Case | Median CPU | Δ CPU | CPU MAD | Elapsed p95 | Maximum elapsed | Max peak RSS KiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| one | 1.826 / 1.860 | 0.032 | 0.017 / 0.014 | 2.045 / 2.074 | 2.060 / 2.130 | 3992 / 4004 |
| tail | 2.191 / 2.227 | 0.037 | 0.031 / 0.032 | 2.624 / 2.648 | 2.631 / 2.668 | 4068 / 4100 |
| long16 | 119.725 / 122.611 | 2.711 | 0.728 / 0.721 | 124.860 / 136.848 | 125.176 / 138.854 | 7756 / 7800 |
| long24 | 126.533 / 127.898 | 1.184 | 1.358 / 2.046 | 135.810 / 136.035 | 138.033 / 148.307 | 11508 / 11548 |
| long32 | 124.222 / 125.362 | 1.247 | 0.859 / 0.662 | 127.515 / 129.199 | 130.636 / 132.515 | 11512 / 11524 |
| cancel-config | 1.951 / 1.890 | -0.058 | 0.032 / 0.034 | 2.246 / 2.244 | 2.262 / 2.263 | 4388 / 4432 |
| after-map-drop | 2.106 / 2.065 | -0.058 | 0.022 / 0.028 | 2.397 / 2.317 | 2.428 / 2.518 | 4392 / 4384 |
| period-ready | 2.380 / 2.489 | 0.101 | 0.071 / 0.080 | 2.777 / 2.875 | 2.779 / 3.802 | 4396 / 4436 |
| bad-close | 8.019 / 8.130 | 0.122 | 0.056 / 0.072 | 8.531 / 8.661 | 8.617 / 8.680 | 4412 / 4432 |

The second table gives median polls and owner-thread CPU in ms. Prep spans configuration to first attempted write and loop ends on entry to close. Zero means the interval never started if no write occurred. Both arms have the same sample-call count. Each nonempty transfer includes an initial EAGAIN, four short writes per complete 129-frame block, and enough 37-frame writes for any partial block. Use the 10th and 21st ordered paired differences of 30 for the descriptive CPU interval. These results include varying load and many comparisons, with no deadline guarantee.

| Case | Hz | Bits | Frames | Accepted | Calls | Polls | Prep | Loop | Δ CPU interval |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| one | 44100 | 16 | 1 | 1 | 2 | 11 / 12 | 0.297 / 0.312 | 0.107 / 0.108 | +0.023 to +0.046 |
| tail | 88200 | 24 | 4097 | 4097 | 128 | 389 / 390 | 0.265 / 0.297 | 0.573 / 0.574 | +0.028 to +0.050 |
| long16 | 96000 | 16 | 960000 | 960000 | 29768 | 89309 / 89310 | 0.283 / 2.951 | 109.895 / 109.931 | +2.011 to +3.360 |
| long24 | 96000 | 24 | 960000 | 960000 | 29768 | 89309 / 89310 | 0.283 / 3.703 | 112.089 / 111.604 | +0.157 to +2.341 |
| long32 | 96000 | 32 | 960000 | 960000 | 29768 | 89309 / 89310 | 0.282 / 2.506 | 111.507 / 111.364 | +0.831 to +1.850 |
| cancel-config | 48000 | 24 | 48000 | 0 | 0 | 0 / 0 | 0.000 / 0.000 | 0.000 / 0.000 | -0.073 to -0.032 |
| after-map-drop | 48000 | 24 | 48000 | 0 | 0 | 0 / 0 | 0.000 / 0.000 | 0.000 / 0.000 | -0.081 to -0.027 |
| period-ready | 48000 | 24 | 48000 | 0 | 0 | 2 / 3 | 0.000 / 0.000 | 0.000 / 0.000 | +0.065 to +0.153 |
| bad-close | 48000 | 24 | 48000 | 48000 | 1490 | 4475 / 4476 | 0.272 / 0.442 | 5.696 / 5.689 | +0.072 to +0.151 |

The additional graph and sample check cost CPU on all three maximum files. In long24, prep rose from 0.283 to 3.703 ms on the transfer owner. The controller already holds an open simulated stream at that point. File access while holding the device can stall for much longer and the current comparison sets no upper bound on that wait. Do not promote the overlay. Reconsider the setup boundary and resource budget before any proposal for live testing. The smaller apparent costs on two failures before the extra re-read cannot establish a speedup.

The [working input digest](../progress.md#inputs-and-offline-verification) was `d2aeeb103e46c2f69e99be918d8c76e8aec43dade0fce5ad9869eb7b80894ffa`. The 270 measured pairs ran between 06:37:40 and 06:38:07 UTC on Linux x86-64 7.0.0-56-generic, 16 logical CPUs, Blood 0.0.29, generic target, Clang 19.1.1. One-minute host load changed from 4.27 to 3.92. Across both arms the runner counted 388354 minor and zero major faults, 546 voluntary and 319 involuntary switches. The local numeric report includes individual observations and warm-ups. These figures give no hardware or release credit.

| Item | SHA-256 |
| --- | --- |
| Linked one-period control | `d4321a2d113f9c2ef681bc77a40cea33798d67004e2e1c88d22224cac4fa06cc` |
| Linked bound plan | `c08476c8bf0d81036e47f2020ad95bb796b1772e4fa74bd7e4193d9d1b191878` |
| `build/dry-pairs-68f70189-97f6-4520-92bf-f98d5b5ed4e0.json` | `54945a4a8115823590c1352956085fcabdce023f71b487371e22fb0d90e70526` |
