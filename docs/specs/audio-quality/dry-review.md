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

## Fresh confirmation

**2027-01-01 UTC, based on `d4ac0eca7b337e210848d4fd7c5507f199403270`.** The bound control still accepted the fixed response and allowed submission after a simulated expiry. The [new overlay](../../../tests/consent.blood.in) uses a random one-use response, a two-second terminal wait and a 15-second lifetime from the start of the prompt. These intervals exercise test paths. No human response time, per-user authentication, process isolation or safe listening duration is established. Keep the grant local to this test invocation.

The first polling test hit the fixture's upper bound for a stream wait. The test double now passes only the separate two-descriptor terminal poll to the OS before any stream. The old clock reset for a write timeout also broke the lifetime clock. Use stalled progress for this case and a positive offset to monotonic time at the named expiry points. In addition to the 12 rate and format combinations above, the [terminal harness](../../../tests/consent.py) checks an old response, EOF, expiry, cancellation and a new successful confirmation. Initially the challenge appeared in redirected stdout. Both review and challenge now go to the controlling pseudo-terminal alone. The harness checks that no challenge appears in redirected stdout, stderr or the cost report. No response is saved or usable for a second action.

| First observed expiry | Accepted frames | Required result |
| --- | ---: | --- |
| On reply | 0 | No opening of a stream |
| During configuration | 0 | Close the configured stream once |
| With first readiness | 0 | Drop then close |
| During first write | 43 | Retain only the accepted prefix, drop and close |
| On checking state before drain | 4097 | Retain all accepted frames, start no drain, drop and close |

The fixture rejects a changed rate or buffer as well as changed identity, precision and mapping. Expiry is checked at guard points and cannot interrupt a blocking operation or recall previously accepted words. The check after configuration still involves files. No period or delivery bound follows for hardware.

After the same build prerequisites, run `python3 -B tests/authority.py -f` and `python3 -B tests/authority_cost.py --runs 30 --fresh`. Both linked executables use the bound plan, a new session with a temporary controlling terminal and an automatic reply after a prompt. The trial adds the new response, terminal handling and age checks. Costs include these differences together. Use the same two warm-ups, alternating pairs, units and statistics as above. The reported polls cover the simulated stream.

| Case | Median CPU | Δ CPU | CPU MAD | Elapsed p95 | Maximum elapsed | Max peak RSS KiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| one | 2.410 / 2.422 | 0.009 | 0.040 / 0.041 | 3.337 / 3.306 | 3.395 / 3.389 | 4040 / 4048 |
| tail | 2.956 / 2.968 | 0.015 | 0.033 / 0.027 | 3.739 / 3.748 | 3.813 / 3.760 | 4080 / 4096 |
| long16 | 124.074 / 124.714 | 0.765 | 1.315 / 1.010 | 129.111 / 127.626 | 131.642 / 129.623 | 7804 / 7780 |
| long24 | 131.392 / 132.711 | 1.150 | 1.706 / 1.720 | 147.436 / 145.324 | 151.082 / 149.011 | 11544 / 11572 |
| long32 | 128.126 / 129.089 | 0.887 | 0.673 / 0.781 | 133.332 / 133.378 | 143.284 / 133.402 | 11560 / 11572 |
| cancel-config | 3.189 / 3.172 | -0.004 | 0.151 / 0.090 | 5.109 / 5.692 | 5.201 / 5.902 | 4444 / 4432 |
| after-map-drop | 2.965 / 3.001 | 0.004 | 0.073 / 0.093 | 4.106 / 4.288 | 4.213 / 4.592 | 4444 / 4432 |
| period-ready | 3.264 / 3.224 | -0.006 | 0.062 / 0.069 | 4.642 / 4.638 | 4.701 / 5.376 | 4372 / 4424 |
| bad-close | 9.170 / 9.271 | 0.072 | 0.120 / 0.143 | 10.864 / 10.951 | 10.990 / 10.997 | 4428 / 4424 |

| Case | Hz | Bits | Frames | Accepted | Calls | Polls | Prep | Loop | Δ CPU interval |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| one | 44100 | 16 | 1 | 1 | 2 | 12 / 12 | 0.281 / 0.277 | 0.098 / 0.096 | -0.022 to +0.046 |
| tail | 88200 | 24 | 4097 | 4097 | 128 | 390 / 390 | 0.300 / 0.292 | 0.574 / 0.580 | -0.010 to +0.044 |
| long16 | 96000 | 16 | 960000 | 960000 | 29768 | 89310 / 89310 | 2.947 / 2.924 | 110.245 / 111.045 | +0.115 to +1.453 |
| long24 | 96000 | 24 | 960000 | 960000 | 29768 | 89310 / 89310 | 3.736 / 3.734 | 113.059 / 114.674 | +0.241 to +3.757 |
| long32 | 96000 | 32 | 960000 | 960000 | 29768 | 89310 / 89310 | 2.534 / 2.502 | 112.291 / 113.400 | +0.416 to +1.254 |
| cancel-config | 48000 | 24 | 48000 | 0 | 0 | 0 / 0 | 0.000 / 0.000 | 0.000 / 0.000 | -0.082 to +0.021 |
| after-map-drop | 48000 | 24 | 48000 | 0 | 0 | 0 / 0 | 0.000 / 0.000 | 0.000 / 0.000 | -0.035 to +0.084 |
| period-ready | 48000 | 24 | 48000 | 0 | 0 | 3 / 3 | 0.000 / 0.000 | 0.000 / 0.000 | -0.056 to +0.053 |
| bad-close | 48000 | 24 | 48000 | 48000 | 1490 | 4476 / 4476 | 0.446 / 0.439 | 5.685 / 5.754 | +0.005 to +0.229 |

In all three maximum cases median paired CPU rose. In long24 the median loop CPU rose from 113.059 to 114.674 ms despite a lower elapsed p95. Do not combine these measurements with the earlier comparison or treat the observed tails as bounds. Across 270 measured pairs there were 510452 minor faults, one major fault, 1088 voluntary and 311 involuntary switches. The run lasted from 06:47:48 to 06:48:16 UTC on the same host with the same toolchain. One-minute load changed from 3.45 to 3.50. Preserve the raw pairs locally, including the failures.

| Item | SHA-256 |
| --- | --- |
| Working inputs | `05d13f1d38b2430eb5fb6aa9d64c32c986e515a51c27d0b10bfe0ba4ef5be273` |
| Linked bound control | `c5e109c33b62af53096d69b759aaafac4be9dfd54b7c59d9064a56fc7f5d037d` |
| Linked expiry trial | `f7e8228f623b9b598b0a13e7f844974baa6106e122133d1cb7128f726d4d274b` |
| `build/fresh-pairs-06249629-021e-478c-bbe7-c9041799cdd6.json` | `fcdddc2ce18fe2d89cd9788a7a38c0539dfe0cc76a5d218ace5757f99e52f29e` |
