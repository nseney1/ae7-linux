# Linked lookahead without a limiter

**2027-01-01 UTC, device-free experiment.** The [test executable](../../../tests/lookahead.blood.in) computes maxima and compares them with [independent answers](../../../tests/lookahead.py). It never changes a sample, assigns a gain or grants a ceiling. Keep the original [serial reference](../../../tests/dynamics.blood.in) and the current transfer owner.

## Question and decision rule

Does a lower total count hide a burst of work inside one period? Require exact integer equality at every frame including ties, the negative S32 endpoint and the last frame. A mismatch, missing interruption or more than four pairwise maximum comparisons in one update of the bounded method disproves that result. Count every update from startup through the last flush. The performance comparison is descriptive. Even an apparently faster implementation stays in the fixture. There is no allowed regression in output or cancellation, and this single-host sample cannot qualify deployment or a deadline.

Start with the [dynamics tests](../../../tests/dynamics.py). The first request for a 481-frame direct comparison failed with `shape`. The first tied-value cost test failed the same way. An early build also rejected an untyped method selector, before any comparisons. The fixture now verifies one reference frame for every answer, rejects an incorrect first or last maximum, a nonzero second oracle field, invalid shape, short oracle and interruption. A peak at frame 31 expires at update 512 with a one-count peak remaining. That boundary passed for periods of 32, 64 and 128 frames.

## Counting convention

At 96000 Hz the lookahead L = 480 represents 5 ms. For each n compute the largest of the two channel magnitudes from n through n + L inclusive, stopping at the source end. Write the expected **negative** magnitude and zero into a separate temporary stereo S32 reference so even 2147483648 is representable. Python computes this with direct slices and no padding. Blood widens before taking the magnitude and verifies the oracle after a delay of L frames. The final L zero updates are equivalent to truncation because the operands are nonnegative.

W = L + 1. Count comparisons of two magnitudes inside the maximum data structure. This excludes forming the common stereo maximum, indices, loop control, scratch management, checking and metering. One period column covers the busiest consecutive P updates at any alignment. Another starts at an integer multiple of P. All methods return the input magnitude directly for L = 0.

* **Direct.** Scan the W-place ring for each output. Cost W − 1 comparisons per output.
* **Block.** Combine a left suffix with a running right prefix. At every complete W-block form its suffixes backwards in one update. Previously used suffixes may be overwritten on the next block. The recomputation can concentrate work.
* **Deque.** Retain decreasing values and their arrival times, removing expired entries and preferring newer ties. A large late peak can displace a long descending run in one update. Include the comparison that ends a search.
* **Bounded.** For W ≥ 2 choose H = floor(W / 2). Track a running maximum per H-frame block. During each block, form one suffix of the preceding block per update in reverse order. A prefix update and a suffix update need at most two comparisons together. Three rotating blocks suffice. This is a fixed-width construction, with no DABA implementation or dependency.

For the last method a window starting in block b first ends at or after (b + 2)H − 1. By then the suffixes for block b are complete. It ends no later than (b + 3)H − 2 for W = 2H and (b + 3)H − 1 for W = 2H + 1. Thus it spans the old suffix and current prefix with at most one intervening complete block. Joining them costs at most two more comparisons. No needed slot has rotated out. The tests cover every delay from 0 to 480, several partial tails, increasing and decreasing runs, ties, silence, periodic impulses and dense values.

At W = 481 the direct and block arrays use 3848 bytes each, the deque uses 7696 and the three-block method uses 5784. These are u64 payloads. Add the common P-entry cost ring, scalar state, storage for both stereo inputs (up to 15360000 bytes together), bounded reader scratch, runtime and allocation overhead. There is no second full output buffer. Counters are u64. The direct scan performs at most 460800000 comparisons over ten seconds. The bounded method uses at most 3841920 including the flush.

## Observed work

Each entry gives **total / one update / any period / aligned period** comparisons. The one-frame, zero-lookahead case used zero comparisons throughout. Periods include warm-up and drain updates in the detector. Pulse spacing was 481, the descending burst had a new maximum every 482 frames, and full-scale ties used FL every fourth frame and FR otherwise. The [stimulus generator](../../../tests/lookahead.py) fixes the levels, phases and bounds.

| Input and P | Direct | Block | Deque | Bounded |
| --- | ---: | ---: | ---: | ---: |
| Pulse, 32 | 131104 / 32 / 1024 / 1024 | 11975 / 33 / 95 / 95 | 4407 / 2 / 63 / 61 | 15919 / 4 / 124 / 124 |
| Dense, 64 | 46080000 / 480 / 30720 / 30720 | 288079 / 481 / 607 / 607 | 192543 / 11 / 135 / 135 | 383917 / 4 / 256 / 256 |
| Burst, 32 | 46080000 / 480 / 15360 / 15360 | 288079 / 481 / 543 / 543 | 192279 / 480 / 511 / 511 | 383917 / 4 / 128 / 128 |
| Tied, 128 | 46080000 / 480 / 61440 / 61440 | 288079 / 481 / 735 / 735 | 96958 / 2 / 256 / 256 | 383917 / 4 / 512 / 512 |
| Fall, 128 | 460800000 / 480 / 61440 / 61440 | 2874567 / 481 / 735 / 735 | 960958 / 2 / 256 / 256 | 3832717 / 4 / 512 / 512 |

The deque used the fewest comparisons on the burst input but spent up to 480 in one update. The bounded construction concentrated at most 128 comparisons in 32 updates. It also used more comparisons over the file. These work counts do not measure available scheduling slack.

## Paired costs

**Build.** The changes on `347c948127de4ef0fbcfdbfaf9e063174f7b79ec` produced disposable dynamics executable SHA-256 `9ac7ef799407acedf4caeea2466a54fcf1818d61f11bf3c3ae6b5d17d73205d4`. Both sides used probe `fb35e4d4d729c857991fd852b56e0d785a7ef13288ea0ea803a87b21580c592f`, Blood 0.0.29 generic x86-64 with Clang 19.1.1, Python 3.12.3, Mint 22.3, Linux 7.0.0-56-generic, i9-9900K, CPUs 0–15 and CPU 0 reporting powersave. No scheduler changes or workers. The suite builder rejects ALSA imports. The probe recorded no device transfers. One-minute load at the endpoints was 9.09 and 6.89 from 05:24:34 to 05:25:32 UTC on 2027-01-01.

**Reading the table.** Each row compares **direct / named method** in the same executable on identical inputs. Labels give stimulus, frames, L and P. Two warm-up pairs retained separately, then 30 measured pairs alternating order. All 225377640 measured frame comparisons passed. Process times in ms include startup, reading both files, computing, comparing, the work counters and exit. Preparation of the independent answers and checking the files afterwards are outside timing. CPU includes child user and system time. Δ is the median paired difference. MAD is median absolute deviation. Wall time uses a monotonic clock and nearest-rank p95. Peak memory is the highest Linux VmHWM per side.

| Workload and trial | Median CPU | Δ CPU | CPU MAD | Elapsed p95 | Maximum elapsed | Maximum peak KiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| zero 1 / 0 / 32 block | 0.747 / 0.747 | 0.006 | 0.030 / 0.019 | 0.991 / 1.031 | 1.004 / 1.072 | 2632 / 2624 |
| zero 1 / 0 / 32 deque | 0.748 / 0.749 | 0.002 | 0.023 / 0.033 | 0.949 / 1.054 | 1.016 / 1.096 | 2628 / 2620 |
| zero 1 / 0 / 32 bounded | 0.736 / 0.713 | -0.007 | 0.029 / 0.016 | 0.935 / 0.972 | 0.935 / 1.002 | 2632 / 2632 |
| pulse 4097 / 32 / 32 block | 0.933 / 0.839 | -0.093 | 0.020 / 0.021 | 1.177 / 1.123 | 1.242 / 1.219 | 2720 / 2712 |
| pulse 4097 / 32 / 32 deque | 0.919 / 0.856 | -0.048 | 0.026 / 0.017 | 1.158 / 1.193 | 1.263 / 1.312 | 2720 / 2724 |
| pulse 4097 / 32 / 32 bounded | 0.911 / 0.904 | -0.007 | 0.020 / 0.018 | 1.098 / 1.089 | 1.105 / 1.112 | 2724 / 2724 |
| dense 96000 / 480 / 64 block | 30.094 / 3.886 | -26.186 | 0.148 / 0.069 | 51.860 / 27.414 | 104.406 / 191.645 | 4156 / 4160 |
| dense 96000 / 480 / 64 deque | 30.238 / 4.751 | -25.490 | 0.184 / 0.053 | 32.493 / 5.182 | 36.553 / 5.463 | 4156 / 4152 |
| dense 96000 / 480 / 64 bounded | 30.307 / 5.209 | -25.066 | 0.169 / 0.064 | 46.491 / 17.847 | 67.993 / 22.715 | 4156 / 4156 |
| burst 96000 / 480 / 32 block | 30.218 / 3.994 | -26.195 | 0.107 / 0.067 | 31.313 / 4.662 | 32.477 / 5.145 | 4156 / 4160 |
| burst 96000 / 480 / 32 deque | 31.116 / 4.848 | -26.085 | 0.751 / 0.187 | 49.608 / 14.934 | 274.033 / 69.757 | 4160 / 4156 |
| burst 96000 / 480 / 32 bounded | 30.301 / 5.178 | -25.046 | 0.221 / 0.077 | 31.117 / 5.920 | 32.265 / 6.510 | 4160 / 4164 |
| tied 96000 / 480 / 128 block | 30.146 / 3.921 | -26.245 | 0.120 / 0.072 | 30.995 / 4.340 | 31.231 / 4.413 | 4152 / 4160 |
| tied 96000 / 480 / 128 deque | 30.118 / 4.369 | -25.744 | 0.110 / 0.072 | 30.796 / 4.788 | 31.938 / 4.936 | 4160 / 4156 |
| tied 96000 / 480 / 128 bounded | 30.345 / 5.258 | -25.098 | 0.138 / 0.067 | 31.449 / 5.538 | 50.443 / 5.628 | 4156 / 4164 |
| fall 960000 / 480 / 128 block | 294.501 / 31.479 | -262.884 | 2.058 / 0.296 | 324.847 / 34.087 | 344.582 / 35.953 | 17660 / 17656 |
| fall 960000 / 480 / 128 deque | 293.172 / 37.688 | -255.103 | 1.033 / 0.366 | 325.337 / 40.988 | 432.588 / 46.304 | 17652 / 17660 |
| fall 960000 / 480 / 128 bounded | 294.470 / 43.169 | -250.739 | 1.927 / 0.309 | 347.102 / 67.269 | 418.672 / 69.423 | 17660 / 17664 |

There were 996347 minor and one major fault, 1116 voluntary and 641 involuntary switches. Keep the long tails. On the dense input one block trial took 191.645 ms elapsed with only 4.409 ms CPU and zero major faults, exceeding the control maximum. The pulse deque trial also raised p95. One host and 30 pairs per row cannot attribute the stalls or establish a rare-tail rate. The lower median CPU for the long cases and the mathematical bound are separate results. Neither justifies live use or replacing the reference.

Local observations, including both complete settings and input digests, are in `build/lookahead-pairs-09c45d11-52a0-4185-ae55-88fbbe4dcc13.json`, SHA-256 `5bf3b5dd07b56dc71ece14d4418465c7b33d759619ddcd073702ae6506692b15`. Reproduce in a private ordinary account without host sound devices. The last command prints measurements as JSON.

```sh
set -eo pipefail
test ! -e /dev/snd
test "$(id -u)" -ne 0
export BLOOD_JOBS=2
make build/version.blood build/analysis_io.so build/pcm.so
python3 -B tests/dynamics.py
python3 -B tests/lookahead.py --runs 30
```
