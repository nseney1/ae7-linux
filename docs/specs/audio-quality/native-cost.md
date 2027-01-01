# Native regression measurements

## Conditions on 2027-01-01 UTC

The CLI with file analysis and the [preserved CLI before that change](../../performance.md#file-analysis-cost) accept the same native commands in this group. Compare each within its own pairs. The input digest for the expanded [CPU audit](../../../tests/benchmark.py) before the reader trial was `550e5b158680fee0e4912c3572470419d4fb65b870000e2937543c37ff4b9e46`, on a working tree based on `b2645097ba73c879409cd93da4cc5b3a53e2140e`. Both builds used Blood 0.0.29, Clang 19.1.1, generic x86-64 and libasound 1.2.11. The i9-9900K exposed 16 logical CPUs on kernel 7.0.0-56-generic with the powersave governor. No host tuning, audio endpoint or real recording was involved.

* Use an ordinary account without `/dev/snd`. Check both executable hashes, reject missing comparison inputs and verify the simulated boundary on each binary before timing. The loaded PCM and control fixtures had SHA-256 `fb35e4d4d729c857991fd852b56e0d785a7ef13288ea0ea803a87b21580c592f` and `dadcbf50bfd3261ffa36234470c90eac2fefc43b40b015a535fb462d07480854`. The setup, old binary and commands refer to this checkout. Do not substitute a similarly named executable.
* The audit initially rejected `--observations`. The [new tests](../../../tests/cpu_tests.py) check that this option needs `--cpu`, that both warmups are separate from the reported samples, and that order, counts, faults and switches match. The default output remains aggregated. The new option reports numeric observations and order without paths or sample bytes.
* Two warm-up pairs precede each workload. Alternate launch order, run serially, collect process user and system CPU, elapsed time, VmHWM, faults, switches, query, call and readiness counts. Retain each observation privately. Compare output, controls and simulated operations including cleanup. For program transfers perform a separate end-to-end byte check on both builds. Verify the same accepted recording digest where applicable. Keep actual driver and recovery claims out of this comparison.
* CPU is user plus system. Each pair in the tables gives earlier / current, except the same-binary control. Time is in ms, memory in KiB. Use medians except for nearest-rank p95 and maximum. Δ is the median of paired differences. Give the 10th and 21st ordered differences for 30 pairs or 40th and 61st for 100. Under independent continuous sampling these cover the median with approximately 95.72% and 96.48% probability respectively. Load is shared, conditions vary, and these are descriptive intervals across many comparisons. No wall time is a test threshold.

```sh
test ! -e /dev/snd && test "$(id -u)" -ne 0
export BLOOD_JOBS=2
make build/ae7 build/sound.so build/pcm.so build/analysis_io.so
python3 -B tests/cpu_tests.py -v
python3 -B tests/benchmark.py --cpu --observations --runs 30 --compare build/pre-q01-pM3oZOHh/ae7 --sha256 b43fba2acf845e061e8844cdfd3f47a54a9f7b5ced54c13e71534ec93a4abe4d
python3 -B tests/benchmark.py --cpu --observations --runs 100 --case status --case levels --case preview24 --compare build/ae7 --sha256 716196a7942e0a3c1c3ece664708ddb3ff7d3e0522abfd1ffe527095b430cce8
python3 -B tests/benchmark.py --cpu --observations --runs 100 --case status --case levels --case preview24 --compare build/pre-q01-pM3oZOHh/ae7 --sha256 b43fba2acf845e061e8844cdfd3f47a54a9f7b5ced54c13e71534ec93a4abe4d
python3 -B tests/benchmark.py --cpu --observations --runs 100 --case program24 --compare build/pre-q01-pM3oZOHh/ae7 --sha256 b43fba2acf845e061e8844cdfd3f47a54a9f7b5ced54c13e71534ec93a4abe4d
```

The first command with 30 pairs covered 28 settings and 840 matched pairs between 04:15:35 and 04:17:07 UTC. One-minute load went from 7.00 to 9.86. The largest median change was +2.579 ms in 24-bit program transfers with short calls. Its interval included zero. The 24-bit preview change of +1.164 ms reproduced the earlier concern. The long elapsed tails of the simulated recording cases include actual temporary file writes and sync. Individual delays cannot be attributed to a particular cause from these numbers.

| Workload | Mode | Median CPU | Δ CPU | Δ interval | p95 elapsed | Max elapsed | Peak KiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| status | none | 1.1965 / 1.23 | 0.0295 | 0.006 to 0.055 | 1.6681 / 1.488 | 1.7624 / 1.5444 | 3552 / 3556 |
| levels | none | 1.1955 / 1.2115 | 0.0185 | -0.008 to 0.039 | 1.4739 / 1.5039 | 1.8396 / 1.5888 | 3566 / 3566 |
| route | none | 1.706 / 1.741 | 0.0285 | -0.004 to 0.062 | 2.2751 / 2.1362 | 2.8148 / 2.1839 | 3690 / 3672 |
| restore | none | 2.479 / 2.544 | 0.0555 | -0.02 to 0.141 | 3.486 / 3.5947 | 3.9372 / 3.9575 | 3676 / 3706 |
| stereo | short | 4.9055 / 4.942 | -0.015 | -0.071 to 0.048 | 6.2762 / 5.9384 | 7.0271 / 5.9538 | 3932 / 3958 |
| stereo | period | 3.905 / 3.991 | 0.0655 | 0.011 to 0.116 | 4.5089 / 4.6748 | 4.6721 / 5.9744 | 3938 / 3962 |
| 5.1 | short | 13.957 / 14.012 | 0.053 | -0.144 to 0.147 | 16.1319 / 15.6771 | 23.0015 / 15.9198 | 3962 / 3966 |
| 5.1 | period | 11.03 / 11.1855 | 0.0945 | 0.034 to 0.178 | 12.3794 / 12.3755 | 12.479 / 12.9112 | 3966 / 3974 |
| duplex | short | 6.223 / 6.296 | 0.084 | -0.07 to 0.158 | 7.0836 / 7.4246 | 7.4819 / 7.5257 | 3960 / 3968 |
| duplex | period | 5.221 / 5.317 | 0.065 | -0.012 to 0.18 | 6.0956 / 6.8066 | 6.6074 / 7.1929 | 3958 / 3990 |
| meter | short | 32.0975 / 32.267 | 0.019 | -0.379 to 0.491 | 34.6388 / 35.9191 | 35.5584 / 36.8747 | 3872 / 3888 |
| meter | period | 15.8165 / 15.8265 | 0.026 | -0.207 to 0.251 | 20.1826 / 18.9099 | 21.4625 / 19.445 | 3898 / 3902 |
| record | short | 42.501 / 43.4735 | 0.417 | -0.817 to 3.131 | 537.6567 / 522.7467 | 568.0509 / 735.4337 | 11478 / 11454 |
| record | period | 24.516 / 24.476 | 0.1305 | -1.17 to 1.691 | 405.1211 / 502.2155 | 419.2413 / 551.8689 | 11456 / 11460 |
| meter16 | short | 34.172 / 34.193 | -0.0885 | -1.605 to 0.823 | 49.9822 / 51.7977 | 50.0625 / 55.6498 | 3896 / 3904 |
| meter16 | period | 15.875 / 16.2515 | 0.4765 | -0.326 to 1.183 | 23.029 / 24.0833 | 24.7506 / 24.4389 | 3872 / 3890 |
| record16 | short | 42.4935 / 43.0615 | -0.0665 | -2.453 to 1.213 | 245.6523 / 196.1835 | 335.2213 / 203.7967 | 7712 / 7704 |
| record16 | period | 18.3445 / 18.303 | 0.175 | -0.098 to 1.173 | 342.3669 / 347.026 | 391.8913 / 374.33 | 7688 / 7716 |
| preview24 | none | 10.401 / 11.339 | 1.164 | 0.792 to 1.619 | 13.3984 / 14.8471 | 13.8589 / 14.9262 | 11328 / 11360 |
| program16 | short | 37.811 / 38.3715 | 0.633 | -0.254 to 1.789 | 45.9759 / 45.9274 | 47.0624 / 56.004 | 7706 / 7704 |
| program16 | period | 18.387 / 19.0885 | 0.5915 | 0.24 to 0.979 | 23.6629 / 27.2789 | 27.1335 / 32.8986 | 7690 / 7704 |
| program24 | short | 50.259 / 53.8105 | 2.579 | -1.586 to 5.829 | 65.6817 / 68.1799 | 69.122 / 68.3329 | 11456 / 11488 |
| program24 | period | 25.234 / 24.857 | 0.5785 | -0.16 to 1.819 | 37.7521 / 51.7385 | 41.3358 / 99.0262 | 11456 / 11466 |
| program32 | short | 54.5525 / 49.5275 | -0.5625 | -2.553 to 2.197 | 65.0751 / 65.3691 | 67.7626 / 65.8413 | 11460 / 11464 |
| program32 | period | 23.5375 / 23.9255 | 0.5535 | -0.779 to 1.917 | 32.796 / 35.5564 | 33.9417 / 36.1934 | 11450 / 11468 |
| marker | marker | 15.299 / 15.311 | 0.1585 | -1.021 to 1.29 | 24.1073 / 24.2204 | 24.2318 / 25.8349 | 4242 / 4252 |
| scaled | marker | 12.919 / 13.0815 | 0.1195 | -0.9 to 0.447 | 22.4429 / 17.4627 | 22.4539 / 21.8138 | 4244 / 4248 |
| sparse | marker | 11.455 / 11.8425 | 0.1565 | 0.036 to 0.295 | 15.8632 / 17.4283 | 16.9976 / 19.0496 | 4240 / 4258 |

## Larger follow-up

The next three runs covered the same-binary control, the earlier comparison for status, levels and preview, and both simulated program transfer sizes. Their one-minute loads were 11.43, 11.24, 11.24 and finally 10.41 between 04:22:40 and 04:23:01 UTC. Each setting has 100 pairs.

| Workload | Mode | Median CPU | Δ CPU | Δ interval | p95 elapsed | Max elapsed | Peak KiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| status self | none | 1.2535 / 1.2395 | -0.007 | -0.026 to 0.024 | 1.7121 / 1.7787 | 1.9251 / 2.5289 | 3570 / 3568 |
| levels self | none | 1.966 / 1.8175 | -0.019 | -0.067 to 0.027 | 3.3964 / 2.7571 | 4.0167 / 3.5383 | 3580 / 3580 |
| preview24 self | none | 11.0805 / 10.9435 | -0.134 | -0.236 to -0.013 | 17.0994 / 16.5826 | 19.0581 / 18.2384 | 11352 / 11356 |
| status | none | 1.729 / 1.801 | 0.025 | -0.034 to 0.076 | 2.4889 / 2.5912 | 3.0108 / 3.4916 | 3560 / 3572 |
| levels | none | 2.138 / 2.1595 | 0.0245 | -0.028 to 0.076 | 3.599 / 3.786 | 5.8157 / 5.428 | 3564 / 3572 |
| preview24 | none | 9.782 / 10.8415 | 1.082 | 0.98 to 1.228 | 12.6148 / 15.3724 | 15.9057 / 18.8567 | 11340 / 11352 |
| program24 | short | 42.6015 / 43.2465 | 1.141 | 0.92 to 1.501 | 66.2678 / 67.5817 | 73.3905 / 96.0269 | 11452 / 11468 |
| program24 | period | 20.684 / 21.6465 | 0.883 | 0.789 to 0.991 | 22.1479 / 22.9082 | 23.6565 / 24.2509 | 11452 / 11468 |

All tested outputs matched. Even the same-binary preview interval excluded zero. This illustrates residual bias or correlation in one run. The repeated larger cost against the earlier artifact warrants investigation. It does not isolate the compiler, binary layout or any individual source change.

| Local report | SHA-256 |
| --- | --- |
| `build/ae7-regress-767b4057-cf19-42b1-878a-acadc10069c9.json` | `2ec3073fefe80fc14b537efd39c92ee98160598b5b058856012c96c9ebf2817e` |
| `build/selfPreview-409f817c-5d3c-4dac-82e6-cb38b9b6a3fd.json` | `7571a91d6e875ccad3e55988c56d6c36c57c78b3641d294f33af9451cb715875` |
| `build/repeatPreview-b0920a80-8557-4481-aee3-cb9bfbe0ba98.json` | `a704bf62fafb65d79831059459d1dbbf36493085ecdbaef10e488fb0b69e36fb` |
| `build/reversePreview-0c6a982d-e959-40b1-8177-d316128b8ae3.json` | `ec9be9d7313f03b21e50eb56192551e1abd52f3703fd8e214f2e260330570aed` |

## Scalar trial conditions

The [reader trial](../../../tests/reader_cost.py) first failed because it did not exist. It compiles a temporary generic executable, replacing just the initial aligned byte comparisons with a single signed little-endian word read and two exact comparisons. Both constants are positive. It retains the original scan order, paths, raw byte checks, support boundary and precision. It never changes a receiver decision or enables an encoded carrier. Verify all three source formats, both byte orders, 36 exact marker placements, 64 one-bit changes, misalignment, same-chunk and next-chunk error order and cancellation. Check identical result lines and source bytes on synthetic files. Use the same native controls, accepted bytes, restoration, requests and scalar arithmetic.

Before timing, require a reduction of at least 0.25 ms at the upper end of the paired CPU interval for the 24-bit preview and no positive upper end for the maximum 24-bit analysis. For the other workloads, treat an increase of more than 5% of control median CPU or 0.05 ms, whichever is larger, as consequential. Apply this bound to the upper end of the paired interval. Also require no p95 elapsed increase over the larger of 10% and 0.30 ms and no peak VmHWM increase over the larger of 5% and 128 KiB on any setting. No output or guard discrepancy is acceptable. An uncertain result keeps the existing reader. This is a local comparison, with no timing assertions in the suite or permission for live action.

## Scalar trial results

Run `BLOOD_JOBS=2 python3 -B tests/reader_cost.py --runs 30` in the same device-free environment. The first paired run started at 04:27:29 UTC after the generic build. Load went from 11.25 to 10.24. The working tree at `619faf31428f2a3cee719c7dfd1d99380cf2ec53` had input digest `40af5eaedd4c763a0403715f5e90e55907933cd2f04a6e19144364db1896751a`. Control is the current CLI `716196a7` above. Trial SHA-256 was `bc36911275107ce6580a80eaa42bcfd779bf7af9ee898cd5552f55fcd2ca956d`. Raw `build/reader-cost-ba973f77-f195-4065-8a3a-df6403e6c457.json` has SHA-256 `2ca961f7c848281518f2c3664d999bba6309669eb2867c875e1a8fc9e5d6297f`.

The first six analysis workloads are the [file analysis cases](../../performance.md#file-analysis-cost). Prefix repeats two near-preambles at 96000 Hz S16. Wide24 repeats both extremes followed by −1 and zero at 96000 Hz. Both last ten seconds. The last rows exercise unchanged native commands through simulated devices only. Entries give control / trial. The Δ column gives the median and interval, in ms.

| Case | Median CPU | Δ CPU interval | p95 elapsed | Max elapsed | Max KiB | Failed cost checks |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| startup | 0.803 / 0.813 | +0.0015 (-0.0080 to +0.0440) | 1.0967 / 1.2399 | 1.1927 / 1.4984 | 2804 / 2808 | none |
| one | 0.8485 / 0.855 | -0.0060 (-0.0360 to +0.0100) | 1.2313 / 1.229 | 1.2598 / 1.2293 | 3000 / 3020 | none |
| tail | 0.976 / 0.967 | +0.0100 (-0.0130 to +0.0340) | 1.1881 / 1.3003 | 1.3033 / 1.4358 | 3064 / 3060 | none |
| second | 2.4705 / 2.619 | +0.1845 (+0.0470 to +0.2500) | 3.7144 / 4.0759 | 3.7785 / 4.1917 | 3400 / 3408 | CPU |
| silence | 20.966 / 21.683 | +1.5565 (+0.0180 to +2.0310) | 30.0495 / 27.3467 | 32.8037 / 27.4087 | 10532 / 10528 | CPU |
| full | 24.959 / 27.2235 | +2.7410 (+1.4580 to +3.7450) | 38.8552 / 48.6396 | 39.8342 / 51.1413 | 10528 / 10528 | CPU, elapsed |
| prefix | 12.924 / 12.782 | -0.2930 (-0.4840 to +0.0330) | 14.5119 / 15.5218 | 15.5689 / 15.992 | 6764 / 6764 | none |
| wide24 | 25.49 / 27.1545 | +1.7065 (+1.2840 to +2.0450) | 37.8633 / 29.1719 | 37.8657 / 30.9639 | 10548 / 10532 | CPU |
| status none | 1.711 / 1.6335 | -0.0255 (-0.0640 to +0.0060) | 2.1933 / 2.2111 | 2.4 / 2.2839 | 3672 / 3632 | none |
| duplex short | 7.1645 / 7.3485 | +0.0495 (-0.3700 to +0.4260) | 11.1046 / 10.8271 | 11.4503 / 11.2822 | 4064 / 4060 | CPU |
| duplex period | 5.6955 / 5.7475 | +0.0870 (-0.0910 to +0.2610) | 8.5212 / 7.1033 | 8.9948 / 7.7813 | 4068 / 4068 | none |
| preview24 none | 10.7345 / 13.2705 | +2.2630 (+2.1460 to +2.6520) | 16.8778 / 21.0956 | 17.4827 / 21.3833 | 11376 / 11436 | CPU, elapsed |
| program16 short | 37.2365 / 37.189 | -0.2560 (-0.7290 to +0.6660) | 55.6764 / 40.1912 | 57.1916 / 40.3061 | 7804 / 7784 | none |
| program16 period | 19.329 / 19.201 | +0.0060 (-0.5000 to +0.9110) | 30.5689 / 29.6694 | 30.8244 / 30.0238 | 7812 / 7808 | none |
| program24 short | 41.67 / 43.432 | +2.0160 (+1.4640 to +2.3620) | 45.1385 / 50.0011 | 46.6327 / 50.6093 | 11576 / 11560 | CPU, elapsed |
| program24 period | 22.368 / 24.449 | +2.2730 (+1.9010 to +2.5330) | 24.9109 / 27.3439 | 31.1056 / 27.4724 | 11568 / 11572 | CPU |
| program32 short | 39.5305 / 40.999 | +1.1270 (+0.4450 to +1.8430) | 46.0971 / 44.1035 | 46.6777 / 45.5266 | 11572 / 11572 | none |
| program32 period | 21.7475 / 23.1645 | +1.7100 (+1.2700 to +1.9840) | 25.2863 / 60.7074 | 90.7611 / 67.9665 | 11584 / 11596 | CPU, elapsed |

**Reject this substitution.** The 24-bit preview cost an additional 2.263 ms of CPU. Even its lower interval end exceeds zero. Neither the 24-bit analysis nor the two transfer sizes showed an improvement. An unchanged status or duplex command can also vary in elapsed time. There is no attribution of an individual stall to any one instruction.

## Second trial conditions

A separate candidate uses the existing generic eight-lane integer operations, then handles the last zero to seven words with a scalar comparison. Test every vector position, all reachable scalar tail lengths, the same two marker orders and the same command refusals. Keep the same control, settings and cost criteria for 30 new pairs. The only intended difference is how the initial scan recognizes the two exact four-byte markers. No device-specific instructions, scheduler settings or dispatch switches are added to the product.

## Eight-lane trial results

The initial runner refused `--lanes`. After adding the candidate, run `BLOOD_JOBS=2 python3 -B tests/reader_cost.py --lanes --runs 30`. Measurement started at 04:33:06 UTC, load 7.70 to 6.64. The working tree at `033aa2bf7658cc945b44b6f51cc022ae695c3007` had input digest `76720fb435cdc2cfdcfe35962acf8c1a1a95adeeb76fa31b0723984e542a6ec4`, including tests under development for the separate codec study. Control and boundary hashes matched the scalar run. The eight-lane trial SHA-256 was `1fab57a9bb690aa386b30b72e1a68f38fdfb3209e59e130bd5dfaf50e84da2bb`. Raw `build/reader-lanes-aca26418-19e6-4ba5-a74a-b334bff7404e.json` has SHA-256 `fcbad916dd86161c0c28d302a218e295fc77ae02706da14660b10b2dba25feb8`. Both variants passed the additional marker placements and scalar tails. These checks also run on the existing executable.

| Case | Median CPU | Δ CPU interval | p95 elapsed | Max elapsed | Max KiB | Failed cost checks |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| startup | 0.7895 / 0.797 | +0.0020 (-0.0240 to +0.0300) | 1.0231 / 1.0852 | 1.0401 / 1.1312 | 2808 / 2808 | none |
| one | 0.817 / 0.8125 | +0.0105 (-0.0080 to +0.0300) | 1.0277 / 1.0734 | 1.03 / 1.1255 | 3004 / 3000 | none |
| tail | 0.958 / 1.009 | +0.0250 (-0.0120 to +0.0480) | 1.4947 / 1.5117 | 1.5344 / 1.5743 | 3064 / 3060 | none |
| second | 2.1255 / 2.138 | +0.0265 (-0.0510 to +0.0620) | 34.4385 / 34.4308 | 40.2264 / 42.5102 | 3408 / 3408 | none |
| silence | 19.198 / 19.602 | +0.2730 (-0.3440 to +0.9700) | 64.7165 / 69.2936 | 76.577 / 118.6389 | 10528 / 10532 | CPU |
| full | 23.539 / 23.7125 | +0.1345 (-0.1250 to +0.3860) | 32.0429 / 32.415 | 33.5372 / 33.2015 | 10560 / 10528 | none |
| prefix | 12.3145 / 12.316 | -0.0400 (-0.1030 to +0.0770) | 13.9095 / 13.5534 | 14.3118 / 18.9505 | 6764 / 6764 | none |
| wide24 | 23.7315 / 24.1405 | +0.4115 (+0.3240 to +0.5630) | 25.643 / 24.9596 | 26.0789 / 27.4877 | 10528 / 10556 | CPU |
| status none | 1.147 / 1.1665 | +0.0085 (-0.0120 to +0.0270) | 1.3425 / 1.4347 | 1.3473 / 1.6033 | 3640 / 3636 | none |
| duplex short | 6.009 / 6.0165 | -0.0220 (-0.0850 to +0.0940) | 20.1407 / 9.0784 | 20.451 / 12.9433 | 4064 / 4064 | none |
| duplex period | 4.8925 / 4.9065 | +0.0070 (-0.0260 to +0.0460) | 5.239 / 5.4565 | 5.2548 / 5.645 | 4064 / 4064 | none |
| preview24 none | 10.367 / 10.9395 | +0.5535 (+0.4260 to +0.7160) | 16.5809 / 18.4176 | 17.8772 / 18.5045 | 11412 / 11420 | CPU, elapsed |
| program16 short | 36.0265 / 35.631 | -0.4465 (-0.9780 to -0.0860) | 40.235 / 37.4959 | 42.3275 / 38.3201 | 7808 / 7800 | none |
| program16 period | 17.7685 / 17.358 | -0.4300 (-0.5700 to -0.3630) | 19.3597 / 19.4711 | 20.3894 / 31.196 | 7808 / 7808 | none |
| program24 short | 39.965 / 40.6915 | +0.6310 (-0.0740 to +1.1060) | 47.1689 / 44.1925 | 51.2309 / 51.8807 | 11560 / 11560 | none |
| program24 period | 22.125 / 22.8 | +0.5515 (+0.2480 to +0.9400) | 25.7817 / 26.7168 | 26.0488 / 29.4821 | 11572 / 11600 | none |
| program32 short | 39.988 / 41.647 | +1.0385 (-0.0080 to +1.4460) | 106.3269 / 53.1069 | 238.3784 / 101.8016 | 11552 / 11568 | none |
| program32 period | 20.991 / 21.408 | +0.6295 (+0.3260 to +1.1890) | 35.2993 / 36.2218 | 40.7435 / 39.7149 | 11572 / 11560 | CPU |

**Retain the original reader.** The eight-lane check failed the preview and maximum 24-bit CPU criteria. The preview elapsed p95 rose from 16.5809 to 18.4176 ms. Do not compare the absolute timings of the two trials across different loads. Neither isolated substitution demonstrates that the preamble scan caused the regression. Further work would need to distinguish code generation, sample validation, snapshot construction and memory traffic without dropping a check.
