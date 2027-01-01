# When a filter still has state at zero reported energy

**2027-01-01 UTC, Q08 and Q15.** The [filter test](../../../tests/filter.py) had 65 input frames and 64 further frames. Its energy estimate alone cannot tell whether another sample would be nonzero after a longer decay. The first `python3 -B tests/filter.py -v Filter.test_decay_underflow` returned 1 with `invalid trial` from the program. The new comparison applies only to a generated stereo impulse and other test sequences in the uninstalled filter executable. The shipping summary, dry bytes, native route and host floating-point settings stay unchanged.

## Hypotheses and checks

Use the original peaking cut at one quarter of the sampling rate, Q of one and center amplitude of one half. In the [existing recurrence](../../../tests/filter.blood.in), append 64 zeros after N frames. If its remaining states are u and v, two further zero inputs should produce exactly u and v, in order. Test this with an independent rerun extending the input by two zeros. Require unchanged output through N+64 and check the next two samples directly. This isolates the state from energy computed as (u² + v²)/(1 − a₂²). A rounded zero here can hide two further nonzero samples.

* Start with one signed 32-bit negative endpoint on FL and a single positive count on FR, then zeros, at 48000 Hz. Compare the result at 512 frames. Exercise silence, one frame, both polarities, offset impulses, near cancellation, the transition to subnormal values, the last nonzero output and a long zero suffix. Check all four source rates. Reject an invalid request before reading any file.
* The arithmetic model is binary64, rounded to nearest with ties to even after each operation, starting at zero. Recompute each multiplication and addition with a separate rational reference. Compare every resulting word including both extra samples, energy and the active state. Separately count nonzero magnitudes with exponent field zero. A one-bit difference fails even if the absolute amplitude error is negligible. An implementation flushing small results to zero cannot stand in for this reference. Do not change floating-point modes.
* For matched costs, require an identical first run and extension on both arms. Then compare repeated verification of that output with a fresh zero-state filter and verification on each pass. Include allocation and cleanup, output and interruption checks. Cap each input at 1024 frames and the number of passes at 1024. Across the repeated passes allow at most 960000 frames including the 64-frame tails. These are independent finite runs. They do not test state carry between streams.
* Measure after the subprocess checks with two alternating warm-up pairs and 30 alternating measured pairs. Use the same binary, generated source and number of checked words per pair. Report CPU, variation, elapsed tails and resident peak for each workload. Make no timing assertion. This experiment measures the total additional work of running the filter in the test. It cannot isolate the cost of an individual instruction or establish a processor mode, a device deadline or audibility.

## Exact outputs

The [check](../../../tests/decay.blood.in) runs inside the disposable filter executable. It reads only the generated local S32 stereo file named `source` in the test directory. Both arms validate the source with the ordinary PCM reader. They scale the signed words by 2⁻³¹, use the original [section](../../../tests/filter.blood.in) and compare the repeated output and extension. The command is restricted to tests. Each response is one line of at most 65536 bytes. No such mode exists in `ae7`.

The [separate reference](../../../tests/decay_cost.py) computes the square root of one half by integer square root and a midpoint comparison in units of 2⁻⁵³. It evaluates each later operation as a rational number, rounding by integer quotient and remainder. The step for a nonzero magnitude of binary exponent e is 2 raised to max(e−52, −1074). The smallest step is retained below the normal range. A tie increments only an odd quotient. Require an exact round trip for the final bit representation. Use the two-frame delayed input and output directly, with the rounding points of the original section, instead of advancing its two stored states.

The rounded coefficients b₀, b₂ and a₂ were `0x1.95f619980c434p-1`, `0x1.83c4999049935p-2` and `0x1.5f619980c4339p-3`. This fixed filter has b₁ = a₁ = 0. The reference compares the binary64 output of the stated order of operations. A fused expression, extended precision or a different operation order requires its own comparison. See the [source review](research.md#frequency-response-and-stability).

1. The [four additional cases](../../../tests/filter.py) include 29 combinations of rate, input, length and repeat count, checked under both methods. All 58 invocations matched 89,424 output words including both following samples per channel. Of the main words, 1,058 were subnormal. Separate checks inside the disposable program verified 25,566,564 repeated words across both methods. A repeated observation of one word is not a new input.
2. With N = 512 and impulses (−2147483648, 1) followed by zeros, both squared-energy results were exactly zero. The following FL and FR values were `0x1.0f978fd3514dfp-732` and `-0x1.0f978fd3514dfp-763`. Both subsequent values were zero. The nonzero first sample suffices to show the state had not yet cleared. Among 116 channel results, 70 had nonzero state and 44 of those had already lost their energy to rounding.
3. For that input pattern, the FR energy changed from two smallest subnormal units to zero between N = 334 and 335. The FL energy changed from four units to zero between N = 358 and 359. With 1024 input frames the last nonzero main samples were FL index 844 and FR index 820, counting from zero. The next pair first cleared between N = 780 and 781 on FL and between N = 756 and 757 on FR. Here clear concerns the realized binary64 state. It says nothing about infinite precision or acoustic decay.
4. To test near cancellation, start at (−2147483648, 2147483647), then insert (657171603, −657171603) at index two. The first pair generates a delayed contribution approximately opposite to the second pair’s direct term. The output at two was −1.456042 × 10⁻¹⁰ and +3.261583 × 10⁻¹¹. At index 846 the two responses reached opposite signs of the smallest positive binary64 magnitude. Replacing the positive output with zero failed the comparison, as did removing the two-unit sample at index 844 in the impulse case.
5. For delayed input use FR maximum at N−2 and FL −1 at N−1. For dense input alternate the signed endpoints and exchange the channels on each frame. Silence uses only zeros. Responses on the rates 44100, 48000, 88200 and 96000 Hz use the same normalized coefficients. The physical center frequency changes.

## Reproduction

Use the [device-free environment](../progress.md#inputs-and-offline-verification). Only the synthetic fixture has this interface. The tests check invalid counts, unknown methods, missing files, input integrity, both arms, repeated runs and altered results.

```sh
set -eo pipefail
test ! -e /dev/snd
test "$(id -u)" -ne 0
export BLOOD_JOBS=2
make build/version.blood build/pcm.so build/analysis_io.so
python3 -B tests/filter.py -v -f
python3 -B tests/render.py -v -f
python3 -B tests/decay_cost.py --runs 2
umask 077
results=$(mktemp build/decay-XXXXXXXX)
python3 -B tests/decay_cost.py --runs 30 >"$results"
sha256sum "$results"
```

The first `Filter.test_decay_comparison` failed with exit 2 because the new comparison command did not exist. A later test found only four of eight expected interruptions. The two methods now test input, calculation before the extension and emission. For long repetitions they also inject a signal on the 41st cancellation read. In each pre-output case require exit 1 with the exact cancellation error and no result. At emission the restored mask permits SIGINT to terminate the process. The full run included 76 checks, outside timings. All 13 filter and 13 rendering tests passed. All ten workloads completed the short comparison before measurement.

## Measurements on 2027-01-01 UTC

The working checkout was based on `151d89db7a853427b7de0b88a4af7d91ac2d27ef` with [inputs](../progress.md#inputs-and-offline-verification) `40a1e2cf09faa0663d13c394257883ec549ed2c4c9357e0fdf8b3740ae906953` before and after. The filter executable matched the functional check. Retain the observation file privately. Its contents include timings, counts and hashes, with no sample arrays.

| Item | SHA-256 |
| --- | --- |
| Filter test | `6a5f2785d8e6813aa20ae64cc1dba786f9c15c1570d45ae31c32b637b72d5bda` |
| VmHWM fixture | `406fd57b1d6d9842a2a9ae878b32336255d933e7d789344478d58b0abd58f8d0` |
| Interruption fixture | `dd24af6f57dedbd06f54c6cee3e0a8d9d5960085561595b5281f04e0891087ae` |
| Local `build/tail-pairs-af0bb0e0-7249-4c19-a345-75e2c49aaefb.json` | `8d0b14e821e18828ca6cccec6afb4b740d8e1c539f510402e8f2942a954a127c` |

Blood 0.0.29 with Clang 19.1.1, generic target, Linux 7.0.0-56-generic, x86_64, Intel Core i9-9900K with 16 available logical CPUs and Python 3.12.3 using `clock_gettime(CLOCK_MONOTONIC)`. One-minute load changed from 11.82 to 11.51 between 11:25:01 and 11:25:05 UTC. The governor was `powersave` with `balance_performance`. Process CPU and address space limits were unlimited. Cgroup ceilings were unavailable. Other processes could run. Across 300 measured pairs the children recorded 70,599 minor and 0 major faults, 605 voluntary and 230 involuntary switches.

Each repeated pass checks both sides separately. The table counts verified outputs per side per process, excluding the initial response and extension. The subnormal column for each channel gives the count and the zero-based first and last affected indices per pass. Rounded means nonzero state but zero reported energy. Active has nonzero energy. Clear has two zero following words. Each arm compared 382,387,260 repeated words in measured passes, including 3,241,890 subnormal words.

| Input | Hz | Frames | Passes | Checked | FL | FR | State FL / FR |
| --- | ---: | ---: | ---: | ---: | --- | --- | --- |
| one | 44100 | 1 | 1 | 65 | 0 | 0 | active / active |
| short | 48000 | 65 | 1024 | 132096 | 0 | 0 | active / active |
| underflow | 48000 | 512 | 1024 | 589824 | 0 | 0 | rounded / rounded |
| transition | 88200 | 768 | 1024 | 851968 | 13 (806 to 830) | 21 (780 to 820) | rounded / clear |
| once | 96000 | 1024 | 1 | 1088 | 20 (806 to 844) | 21 (780 to 820) | clear / clear |
| silence | 96000 | 1024 | 882 | 959616 | 0 | 0 | clear / clear |
| pulse | 96000 | 1024 | 882 | 959616 | 20 (806 to 844) | 21 (780 to 820) | clear / clear |
| delayed | 96000 | 1024 | 882 | 959616 | 0 | 0 | active / active |
| cancel | 96000 | 1024 | 882 | 959616 | 21 (806 to 846) | 21 (806 to 846) | clear / clear |
| dense | 96000 | 1024 | 882 | 959616 | 0 | 0 | active / active |

All columns show checking / repeating. Times in ms give the median process CPU, median paired change with 10th to 21st ordered differences, median absolute deviation of CPU, median elapsed, nearest-rank elapsed p95 and maximum elapsed. The last column is maximum VmHWM in KiB. Both warm-up pairs are excluded. Elapsed tails describe a whole invocation.

| Input | Frames | CPU | CPU change (interval) | CPU MAD | Elapsed | p95 | Max | Peak KiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| one | 1 | 0.7495 / 0.7385 | -0.0010 (-0.0320 to +0.0110) | 0.0335 / 0.0305 | 0.8972 / 0.8685 | 1.0321 / 1.0385 | 1.1017 / 1.1311 | 2636 / 2636 |
| short | 65 | 1.8530 / 2.3540 | +0.4925 (+0.4640 to +0.5180) | 0.0660 / 0.0430 | 2.0029 / 2.4941 | 2.2543 / 2.7316 | 2.2825 / 2.8555 | 2644 / 2644 |
| underflow | 512 | 2.4405 / 4.7885 | +2.2865 (+2.2080 to +2.3740) | 0.1370 / 0.2000 | 2.6269 / 4.9802 | 3.8473 / 7.7411 | 3.9996 / 8.8669 | 2668 / 2668 |
| transition | 768 | 2.8190 / 7.6485 | +4.5585 (+4.4220 to +5.0520) | 0.1110 / 0.5325 | 3.0187 / 7.8921 | 4.4420 / 11.0353 | 4.5278 / 11.8880 | 2688 / 2688 |
| once | 1024 | 0.9940 / 1.0025 | +0.0000 (-0.0360 to +0.0380) | 0.0430 / 0.0455 | 1.1550 / 1.1610 | 1.4009 / 1.3423 | 1.4836 / 1.3784 | 2700 / 2700 |
| silence | 1024 | 2.8305 / 6.4035 | +3.5610 (+3.5190 to +3.5960) | 0.0570 / 0.0700 | 3.0448 / 6.6077 | 3.2930 / 6.8487 | 3.3906 / 6.9068 | 2688 / 2692 |
| pulse | 1024 | 2.9555 / 7.8155 | +4.8380 (+4.7670 to +4.9030) | 0.0840 / 0.1215 | 3.1787 / 8.0623 | 3.4385 / 9.0737 | 4.5443 / 9.4233 | 2700 / 2700 |
| delayed | 1024 | 2.8190 / 6.3830 | +3.5775 (+3.5540 to +3.6100) | 0.0595 / 0.0750 | 3.0161 / 6.6089 | 3.1621 / 6.7479 | 3.1950 / 6.7646 | 2688 / 2692 |
| cancel | 1024 | 2.6785 / 7.4945 | +4.8390 (+4.7850 to +4.8590) | 0.0590 / 0.0680 | 2.8696 / 7.6928 | 3.0791 / 7.9403 | 3.9367 / 7.9443 | 2700 / 2700 |
| dense | 1024 | 2.7705 / 6.3355 | +3.5500 (+3.4950 to +3.5850) | 0.0495 / 0.0570 | 2.9739 / 6.5555 | 3.1568 / 6.7081 | 3.2841 / 6.7565 | 2724 / 2724 |

With 882 passes at 1024 frames, the pulse trial added 4.8380 ms median paired CPU and the near-cancellation case added 4.8390 ms. Silence, delayed impulses and dense input added 3.5610, 3.5775 and 3.5500 ms respectively. The largest observed peak was 2724 KiB and the highest elapsed p95 was 11.0353 ms for the transition test. Both single-pass CPU intervals included zero. The longer measurements motivate testing very quiet tails separately. They do not show how much time an individual instruction took, justify discarding small samples or predict cost or audibility on another host.
