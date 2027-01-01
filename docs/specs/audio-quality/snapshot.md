# Measuring the static file reader

**2027-01-01 UTC, Q15, working tree based on `5e4b930729c4a1e4b6237828574fe74b7e474e6a`.** The [native comparison](native-cost.md) measured higher CPU for the ten-second 24-bit preview after adding file analysis. Two alternate carrier scans failed the acceptance checks. This study separates the cost of reading, checking and storing the initial wide snapshot. The original CLI keeps a single immutable snapshot, checking every byte again after live review. No preview, analysis or measurement in this study sent audio to a device.

## Conditions

Use the [same criteria](native-cost.md#scalar-trial-conditions) on successful inputs. Replicate a promising 30-pair result with 100 new alternating pairs on every workload. Apply the original bounds for other workloads to rejections as well, including the memory and wall-time bounds on an early refusal. Require exact cancellation, diagnostics, no output bytes on failure and an unchanged source. A large early allocation or an uncertain result is a reason to keep the current reader. No timing test gates a build.

On the ordinary device-free account, use the same generic Blood 0.0.29, Clang 19.1.1 and Linux host as in the [original comparison](native-cost.md#conditions-on-2027-01-01-utc). Include process startup, the fixture, output and verification in process costs. Use the child process difference in user plus system CPU and measure its own VmHWM in KiB from the fixture. Use two warm-up pairs followed by alternating measured pairs, never concurrently. Time is in ms. The CPU difference is the median of paired trial minus control. Use the nearest rank for p95, and the largest observed peak memory and elapsed time. Neither maximum is an upper bound for another run.

```sh
test ! -e /dev/snd && test "$(id -u)" -ne 0
export BLOOD_JOBS=2
make build/ae7 build/sound.so build/pcm.so build/analysis_io.so
python3 -B tests/cpu_tests.py -f
python3 -B tests/reader_cost.py --runs 30 --stages
python3 -B tests/reader_cost.py --runs 30 --indexed
python3 -B tests/reader_cost.py --runs 100 --indexed
python3 -B tests/reader_cost.py --runs 30 --indexed --refusals
python3 -B tests/reader_cost.py --runs 30 --chunk
python3 -B tests/reader_cost.py --runs 30 --chunk --refusals
```

## Where the reader spends time

The first [test](../../../tests/cpu_tests.py) failed because `--stages` was unknown. The [temporary builder](../../../tests/reader_build.py) keeps the original reader and adds two copies with clocks around the same operations. The [disposable entry point](../../../tests/stages.blood.in) reads generated wide words using each version, then checks every stored sample, length, source width and peak. Use a repeated sequence of −8388608, 8388607, −1 and 0 or silence in both formats. Only the 24-bit case scales by 256 for the internal S32 snapshot. The plain arm includes frame parsing. As for the initial preview the reader sees no per-chunk cancellation fd. The trial checks cancellation outside it and while verifying the result. The shipped analyzer checks inside the read loop as well.

All three arms rejected a missing file, bad sign extension, carrier preamble, short file, wrong last word that preserves the maximum, interruption during reading and interruption on output. The 21 refusals preserve input bytes. The expected diagnostic for the same-chunk carrier and invalid sample is the carrier error. Interruption on output terminated by SIGINT with no summary.

Inner columns give median owner thread CPU in the trial. Input includes the exact read. Scan covers the existing byte comparisons. Convert includes sign and range checks, alignment, peak tracking and storing. Combined appends directly to the reserved snapshot. Split instead writes one 8192-word scratch vector and times the additional pass to append to the snapshot. Each reader total includes setup, checks and descriptor handling. Medians need not add. Compare combined against plain, then split against a separately timed combined control.

| Width / frames, pattern, trial | Input | Scan | Convert | Extra append | Reader | Control reader |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 24 / 1 rails combined | 0.0037 | 0.0005 | 0.0006 | 0.0000 | 0.0278 | 0.0259 |
| 24 / 1 rails split | 0.0037 | 0.0005 | 0.0006 | 0.0005 | 0.0383 | 0.0270 |
| 24 / 4097 rails combined | 0.0141 | 0.0063 | 0.0247 | 0.0000 | 0.0562 | 0.0483 |
| 24 / 4097 rails split | 0.0140 | 0.0046 | 0.0170 | 0.0167 | 0.0737 | 0.0568 |
| 24 / 960000 rails combined | 0.8777 | 1.3516 | 6.1921 | 0.0000 | 8.5687 | 7.0825 |
| 24 / 960000 rails split | 0.8801 | 0.9471 | 3.8587 | 3.7950 | 9.6374 | 8.6435 |
| 32 / 960000 rails combined | 0.8903 | 1.3536 | 5.4313 | 0.0000 | 7.8298 | 7.1922 |
| 32 / 960000 rails split | 0.8817 | 0.9490 | 3.4483 | 3.7866 | 9.2225 | 7.7918 |
| 24 / 960000 zero combined | 0.8376 | 1.3470 | 6.1610 | 0.0000 | 8.4822 | 7.0537 |
| 24 / 960000 zero split | 0.8616 | 0.9457 | 3.8487 | 3.7645 | 9.5522 | 8.4989 |
| 32 / 960000 zero combined | 0.8378 | 1.3488 | 5.3531 | 0.0000 | 7.6846 | 7.0987 |
| 32 / 960000 zero split | 0.8721 | 0.9455 | 3.4518 | 3.7962 | 9.2073 | 7.7848 |

Process measurements include the final word check. Entries are control / trial. MAD is the median absolute deviation around each side's median.

| Width / frames, pattern, trial | Median CPU | Δ CPU | CPU MAD | Elapsed p95 | Maximum elapsed | Maximum peak KiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 24 / 1 rails combined | 0.721 / 0.724 | 0.007 | 0.031 / 0.027 | 0.932 / 0.965 | 0.956 / 1.003 | 2636 / 2636 |
| 24 / 1 rails split | 0.684 / 0.697 | 0.014 | 0.015 / 0.014 | 0.949 / 0.873 | 1.112 / 1.015 | 2636 / 2668 |
| 24 / 4097 rails combined | 0.732 / 0.738 | 0.001 | 0.016 / 0.018 | 1.004 / 0.954 | 1.034 / 1.230 | 2696 / 2696 |
| 24 / 4097 rails split | 0.733 / 0.753 | 0.017 | 0.016 / 0.020 | 0.895 / 0.934 | 0.895 / 0.938 | 2696 / 2728 |
| 24 / 960000 rails combined | 10.741 / 12.218 | 1.468 | 0.075 / 0.068 | 11.346 / 12.676 | 11.921 / 12.742 | 10164 / 10164 |
| 24 / 960000 rails split | 12.404 / 13.364 | 1.053 | 0.173 / 0.127 | 13.068 / 14.226 | 13.150 / 14.227 | 10164 / 10196 |
| 32 / 960000 rails combined | 10.871 / 11.536 | 0.640 | 0.070 / 0.074 | 11.222 / 11.963 | 11.291 / 11.972 | 10164 / 10164 |
| 32 / 960000 rails split | 11.458 / 12.933 | 1.458 | 0.085 / 0.105 | 12.008 / 13.555 | 12.055 / 13.555 | 10164 / 10196 |
| 24 / 960000 zero combined | 10.989 / 12.431 | 1.483 | 0.175 / 0.106 | 11.669 / 13.357 | 11.816 / 13.523 | 10164 / 10164 |
| 24 / 960000 zero split | 12.481 / 13.588 | 1.039 | 0.164 / 0.185 | 13.017 / 14.143 | 13.192 / 14.255 | 10164 / 10196 |
| 32 / 960000 zero combined | 11.051 / 11.621 | 0.609 | 0.101 / 0.078 | 11.641 / 12.286 | 11.734 / 12.389 | 10164 / 10164 |
| 32 / 960000 zero split | 11.847 / 13.291 | 1.425 | 0.081 / 0.090 | 12.384 / 14.461 | 12.914 / 15.232 | 10164 / 10196 |

Adding the probes alone raised process CPU by 1.468 ms on the full 24-bit pattern. Code generation can change even outside a probe, as evidenced by different times for the unchanged scan in the split arm. The extra scratch increased the maximum peak by 32 KiB. Storing was a substantial part of the work. The figures cannot assign an uninstrumented change to a single instruction.

## Indexed storage

The first request for `--indexed` returned 2. The [runner](../../../tests/reader_cost.py) now makes a separate generic executable that initializes the entire wide snapshot with zero and then writes each decoded sample at its final index. It keeps all checks and the narrow path. The [scalar trial](native-cost.md#scalar-trial-results) describes the same cases and table convention. Intervals use the 10th and 21st ordered paired differences of 30 or the 40th and 61st of 100. Correlation, system load and multiple comparisons limit inference.

### First run

| Case | Median CPU | Δ CPU interval | p95 elapsed | Max elapsed | Max KiB | Failed cost checks |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| startup | 0.6910 / 0.6940 | +0.0090 (-0.0020 to +0.0200) | 0.8590 / 0.8723 | 0.8614 / 0.9007 | 2808 / 2808 | none |
| one | 0.7185 / 0.7180 | +0.0025 (-0.0100 to +0.0120) | 0.9009 / 0.8838 | 0.9315 / 0.9212 | 3004 / 3000 | none |
| tail | 0.7855 / 0.7860 | -0.0025 (-0.0110 to +0.0030) | 0.9859 / 0.9524 | 0.9868 / 0.9982 | 3060 / 3096 | none |
| second | 1.7055 / 1.6900 | -0.0065 (-0.0260 to +0.0080) | 1.9223 / 2.1181 | 1.9393 / 2.2801 | 3372 / 3404 | none |
| silence | 17.6555 / 15.9300 | -1.7070 (-1.7750 to -1.6230) | 40.9733 / 22.8200 | 122.7763 / 81.0627 | 10528 / 10528 | none |
| full | 22.7445 / 21.3640 | -1.4400 (-1.4990 to -1.3860) | 23.3454 / 22.0587 | 23.7388 / 22.2950 | 10528 / 10528 | none |
| prefix | 12.0265 / 11.7130 | -0.3285 (-0.3610 to -0.2950) | 12.3895 / 12.1778 | 12.4427 / 12.3279 | 6760 / 6764 | none |
| wide24 | 23.3700 / 22.9160 | -0.4840 (-0.5960 to -0.3170) | 23.9643 / 23.6920 | 24.2986 / 23.7147 | 10532 / 10528 | none |
| status none | 1.1270 / 1.1310 | +0.0065 (-0.0150 to +0.0170) | 1.2872 / 1.3017 | 1.3086 / 1.3532 | 3640 / 3628 | none |
| duplex short | 5.8150 / 5.8200 | -0.0070 (-0.0260 to +0.0120) | 6.0953 / 6.0949 | 6.2234 / 6.1760 | 4064 / 4064 | none |
| duplex period | 4.9030 / 4.9135 | +0.0175 (-0.0050 to +0.0390) | 5.4499 / 5.4761 | 5.4677 / 5.5491 | 4064 / 4060 | none |
| preview24 none | 9.9720 / 9.6330 | -0.4105 (-0.5130 to -0.2870) | 10.7862 / 10.3730 | 11.2784 / 10.5716 | 11448 / 11420 | none |
| program16 short | 35.5780 / 35.0255 | -0.4330 (-1.0490 to -0.2090) | 37.5638 / 36.3436 | 45.1218 / 49.4779 | 7812 / 7808 | none |
| program16 period | 17.7175 / 17.3330 | -0.4205 (-0.5510 to -0.3380) | 18.4098 / 18.2926 | 18.7922 / 18.5713 | 7808 / 7816 | none |
| program24 short | 39.2995 / 38.7650 | -0.4340 (-0.8320 to -0.2700) | 40.3865 / 42.8348 | 40.6388 / 47.6373 | 11568 / 11572 | none |
| program24 period | 21.3825 / 20.8250 | -0.4915 (-0.6820 to -0.3510) | 22.1606 / 21.7336 | 23.4170 / 22.1522 | 11572 / 11560 | none |
| program32 short | 38.1180 / 36.5475 | -1.5630 (-1.7730 to -1.4210) | 47.8295 / 38.4583 | 57.0608 / 40.4869 | 11572 / 11572 | none |
| program32 period | 20.1570 / 18.6250 | -1.5280 (-1.5760 to -1.4000) | 21.4558 / 19.3811 | 22.1838 / 21.2523 | 11576 / 11572 | none |

All 18 workloads passed this first screen, including the 24-bit preview. The 16-bit case changed too, despite no change to its storage operation. Do not attribute the full difference to one cause.

### Repeat

| Case | Median CPU | Δ CPU interval | p95 elapsed | Max elapsed | Max KiB | Failed cost checks |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| startup | 0.6995 / 0.6970 | -0.0010 (-0.0050 to +0.0030) | 0.8920 / 0.8745 | 1.4081 / 1.0969 | 2816 / 2808 | none |
| one | 0.7330 / 0.7240 | -0.0065 (-0.0120 to +0.0010) | 0.9508 / 0.9530 | 1.2028 / 1.1849 | 3000 / 3028 | none |
| tail | 0.8325 / 0.8315 | -0.0040 (-0.0100 to +0.0040) | 1.0566 / 1.0482 | 1.0896 / 1.1344 | 3064 / 3064 | none |
| second | 1.7550 / 1.7540 | +0.0010 (-0.0180 to +0.0140) | 2.2956 / 2.3016 | 3.4064 / 2.4588 | 3408 / 3408 | none |
| silence | 17.5180 / 15.8360 | -1.7065 (-1.7270 to -1.6660) | 18.5286 / 16.6170 | 29.2481 / 23.3978 | 10532 / 10560 | none |
| full | 22.8080 / 21.3430 | -1.4835 (-1.5360 to -1.4600) | 23.7562 / 21.9875 | 27.5192 / 22.4411 | 10532 / 10528 | none |
| prefix | 12.0610 / 11.7145 | -0.3445 (-0.3880 to -0.2950) | 12.6713 / 12.2056 | 13.9750 / 13.5496 | 6764 / 6764 | none |
| wide24 | 23.3545 / 22.9630 | -0.3965 (-0.4220 to -0.3460) | 23.9886 / 23.5950 | 24.1926 / 24.3625 | 10532 / 10528 | none |
| status none | 1.2975 / 1.2950 | +0.0035 (-0.0100 to +0.0200) | 1.6344 / 1.6426 | 2.4394 / 1.9647 | 3668 / 3664 | none |
| duplex short | 6.0655 / 6.0720 | +0.0070 (-0.0180 to +0.0390) | 6.6916 / 7.3691 | 7.6863 / 11.6344 | 4064 / 4064 | elapsed |
| duplex period | 5.0100 / 5.0205 | +0.0040 (-0.0130 to +0.0200) | 5.4580 / 5.3972 | 6.6494 / 6.2564 | 4096 / 4064 | none |
| preview24 none | 9.8020 / 9.4175 | -0.4080 (-0.4380 to -0.3540) | 10.4974 / 9.8788 | 16.0914 / 10.8524 | 11452 / 11428 | none |
| program16 short | 35.1835 / 34.6095 | -0.5135 (-0.6520 to -0.4170) | 36.0737 / 35.5660 | 37.8651 / 55.8420 | 7816 / 7812 | none |
| program16 period | 17.5555 / 17.0835 | -0.4485 (-0.5010 to -0.4210) | 18.1448 / 17.8720 | 21.8413 / 23.8906 | 7824 / 7808 | none |
| program24 short | 38.8475 / 38.2965 | -0.5590 (-0.7190 to -0.4180) | 40.2642 / 39.4511 | 46.9669 / 42.0686 | 11572 / 11576 | none |
| program24 period | 21.4285 / 20.7780 | -0.5770 (-0.6320 to -0.5070) | 22.5073 / 22.3310 | 145.6323 / 36.0247 | 11572 / 11572 | none |
| program32 short | 37.8540 / 36.3540 | -1.5175 (-1.6890 to -1.3410) | 39.5614 / 38.6421 | 53.4389 / 58.5092 | 11572 / 11572 | none |
| program32 period | 20.2250 / 18.6545 | -1.5330 (-1.6260 to -1.4660) | 21.2606 / 19.5859 | 32.6345 / 25.2394 | 11600 / 11572 | none |

Preview CPU fell again. The duplex short p95 rose from 6.6916 to 7.3691 ms, exceeding the 10% bound. That control never uses the file path. The repeat cannot establish a cause, or erase the failed check.

### Failed inputs

The initial request for `--refusals` returned 2. Feed a declared ten seconds at 96 kHz and 24-bit signed stereo. The size case is short by one byte. Head and last replace one word with positive 8388608, which is out of range. Marker starts with a forbidden preamble. The remaining rows inject a first read failure, SIGINT during that read, SIGINT during accumulation, and a changed descriptor identity at final validation. Compare exact exit status 1, empty stdout, the expected one-line error, no PCM activity and unchanged input on each arm. Profile the same injected faults on each side.

| Case | Median CPU | Δ CPU interval | p95 elapsed | Max elapsed | Max KiB | Median minor faults | Failed cost checks |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| size | 0.9580 / 0.9465 | -0.0105 (-0.0240 to +0.0220) | 1.2087 / 1.2247 | 1.2210 / 1.2525 | 2932 / 2932 | 111.0 / 111.0 | none |
| head | 0.8630 / 0.9155 | +0.0640 (+0.0450 to +0.0720) | 1.0711 / 1.1683 | 1.0915 / 1.1691 | 3028 / 3196 | 121.0 / 153.0 | CPU, RSS |
| last | 8.9740 / 8.5790 | -0.4040 (-0.4600 to -0.3290) | 30.6106 / 27.5538 | 50.3659 / 48.2995 | 10496 / 10528 | 1994.0 / 1994.0 | none |
| marker | 0.8570 / 0.9225 | +0.0600 (+0.0450 to +0.0700) | 1.0593 / 1.1071 | 1.0641 / 1.1805 | 3032 / 3156 | 121.0 / 153.0 | CPU |
| io | 0.9165 / 0.9785 | +0.0595 (+0.0320 to +0.0780) | 1.2020 / 1.2453 | 1.3373 / 1.3933 | 2964 / 3096 | 121.0 / 153.0 | CPU |
| interrupt | 0.9400 / 1.0125 | +0.0605 (+0.0340 to +0.0820) | 1.2316 / 1.2844 | 1.2464 / 1.3026 | 3092 / 3188 | 135.0 / 160.0 | CPU |
| calculation | 9.2300 / 8.7925 | -0.4240 (-0.4600 to -0.3810) | 9.7875 / 9.3287 | 9.8959 / 9.4647 | 10556 / 10556 | 2002.0 / 2002.0 | none |
| swap | 9.2480 / 8.8165 | -0.4105 (-0.5110 to -0.3730) | 9.6284 / 9.1899 | 9.6602 / 9.3405 | 10484 / 10488 | 2000.0 / 2001.0 | none |

The invalid first sample cost 0.0640 ms more median paired CPU, raised maximum peak RSS from 3028 to 3196 KiB and increased the median count of minor faults from 121 to 153. The size mismatch precedes snapshot construction. Logical vector length cannot be used to infer resident memory. Keep the indexed variant out of the product.

## Chunk accumulator

The first `--chunk` request returned 2. The first standalone preview check then tried to use the device fixture as a context manager. Explicit setup and cleanup fixed that test error. Require a single peak at each end of two full chunks and in either slot of the remaining frame, at 24 and 32 bits. These twelve additional preview checks run outside the timed pairs. They were added after the indexed measurements.

Leave the existing allocation and appends in place. Hold the exact running wide peak in a local variable starting with the last chunk’s maximum. Write it back once per complete or partial chunk after successful decoding. Keep the narrow reader, raw validation, cancellation and full recheck. Apply the same criteria and use the same control.

| Case | Median CPU | Δ CPU interval | p95 elapsed | Max elapsed | Max KiB | Failed cost checks |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| startup | 0.6960 / 0.6935 | -0.0045 (-0.0120 to +0.0190) | 0.8901 / 0.9373 | 0.9606 / 0.9694 | 2808 / 2804 | none |
| one | 0.7185 / 0.7170 | +0.0055 (-0.0090 to +0.0120) | 0.8737 / 0.8948 | 0.8917 / 0.9336 | 3004 / 3004 | none |
| tail | 0.7945 / 0.7945 | +0.0145 (-0.0060 to +0.0190) | 0.9525 / 0.9686 | 0.9583 / 0.9706 | 3064 / 3060 | none |
| second | 1.7120 / 1.7555 | +0.0410 (+0.0210 to +0.0690) | 2.0029 / 2.0176 | 2.1256 / 2.0450 | 3408 / 3404 | none |
| silence | 17.8195 / 18.7650 | +0.9080 (+0.8030 to +1.0320) | 24.7917 / 20.2847 | 27.3272 / 21.5567 | 10532 / 10528 | CPU |
| full | 22.9650 / 24.1975 | +1.2755 (+1.1390 to +1.3990) | 29.2330 / 26.9675 | 163.2402 / 34.7897 | 10528 / 10528 | CPU |
| prefix | 12.0830 / 11.9600 | -0.0650 (-0.1450 to -0.0070) | 12.6006 / 12.5666 | 12.8004 / 12.5803 | 6764 / 6788 | none |
| wide24 | 23.3270 / 24.0490 | +0.8015 (+0.7270 to +0.9090) | 24.1166 / 24.8256 | 24.1940 / 25.3420 | 10528 / 10528 | CPU |
| status none | 1.0910 / 1.0915 | +0.0035 (-0.0120 to +0.0110) | 1.2631 / 1.2685 | 1.2688 / 1.2869 | 3640 / 3640 | none |
| duplex short | 5.8675 / 5.8650 | -0.0075 (-0.0750 to +0.0390) | 6.5960 / 6.5465 | 6.6396 / 6.5525 | 4064 / 4064 | none |
| duplex period | 4.9700 / 5.0410 | +0.0135 (-0.0210 to +0.0390) | 5.5570 / 5.5099 | 6.0485 / 5.5771 | 4064 / 4068 | none |
| preview24 none | 9.6975 / 10.5535 | +0.8530 (+0.7820 to +0.9460) | 10.1520 / 11.0295 | 10.1554 / 11.2188 | 11420 / 11420 | CPU |
| program16 short | 35.2455 / 34.3145 | -0.9495 (-1.0590 to -0.7800) | 35.7302 / 35.8227 | 35.9119 / 38.0852 | 7808 / 7792 | none |
| program16 period | 17.5620 / 16.6965 | -0.9280 (-1.0560 to -0.8140) | 18.1717 / 17.3197 | 18.1803 / 17.4082 | 7808 / 7808 | none |
| program24 short | 38.8235 / 39.2740 | +0.4835 (+0.2360 to +0.8250) | 40.3132 / 40.1016 | 40.4852 / 40.2180 | 11568 / 11568 | none |
| program24 period | 21.1825 / 21.9355 | +0.6435 (+0.5040 to +0.7890) | 22.4415 / 22.8532 | 22.4841 / 22.9517 | 11572 / 11572 | none |
| program32 short | 37.7155 / 37.9805 | +0.1905 (-0.0170 to +0.4460) | 39.0834 / 38.9302 | 47.4898 / 39.5022 | 11576 / 11568 | none |
| program32 period | 20.1530 / 20.5620 | +0.4545 (+0.2880 to +0.5700) | 20.8718 / 21.3429 | 21.4320 / 21.9855 | 11572 / 11572 | none |

| Case | Median CPU | Δ CPU interval | p95 elapsed | Max elapsed | Max KiB | Median minor faults | Failed cost checks |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| size | 0.8895 / 0.8935 | +0.0000 (-0.0130 to +0.0150) | 1.1482 / 1.1298 | 1.2013 / 1.1320 | 2900 / 2936 | 111.0 / 111.0 | none |
| head | 0.9730 / 0.9850 | +0.0190 (+0.0040 to +0.0340) | 1.2925 / 1.3091 | 1.2972 / 1.4359 | 3000 / 3000 | 121.0 / 121.0 | none |
| last | 9.2175 / 10.0595 | +0.8740 (+0.8400 to +0.9240) | 9.8613 / 10.7551 | 10.0316 / 10.7743 | 10516 / 10528 | 1994.0 / 1994.0 | CPU |
| marker | 0.9405 / 0.9350 | +0.0080 (-0.0190 to +0.0310) | 1.2511 / 1.1617 | 1.2652 / 1.3123 | 3032 / 3036 | 121.0 / 121.0 | none |
| io | 0.9415 / 0.9535 | +0.0125 (-0.0010 to +0.0360) | 1.2214 / 1.2063 | 1.2515 / 1.2594 | 2968 / 2968 | 121.0 / 121.0 | none |
| interrupt | 0.9775 / 0.9885 | +0.0085 (-0.0020 to +0.0390) | 1.2082 / 1.2545 | 1.2252 / 1.3414 | 3124 / 3092 | 135.0 / 135.0 | none |
| calculation | 9.2875 / 10.0600 | +0.8075 (+0.7470 to +0.8570) | 9.6956 / 10.5158 | 9.7234 / 10.6704 | 10552 / 10556 | 2002.0 / 2002.0 | CPU |
| swap | 9.3140 / 10.1255 | +0.8370 (+0.7890 to +0.8630) | 10.0047 / 10.8253 | 10.0312 / 10.8421 | 10468 / 10492 | 2000.0 / 2000.0 | CPU |

The chunk trial left the first invalid word's peak RSS unchanged. It increased the 24-bit preview by 0.8530 ms paired CPU and the late sign error by 0.8740 ms. That fails the initial screen. No repeat or substitution in the CLI. Keep the earlier regression visible. A future trial needs a distinct reason to expect better cost on both early and late paths, with unchanged byte checking and per-chunk cancellation.

## Copying validated blocks

**2027-01-01 UTC.** Two new [subprocess checks](../../../tests/cpu_tests.py) first exited 2 because `--bulk` was unknown. The [disposable reader](../../../tests/reader_cost.py) now fills a scratch vector of at most 8192 signed 32-bit words on the initial wide read. It shortens only the final partial block and appends each valid block once. This avoids touching later pages on an early error. Keep the same raw carrier scan, signed validation, cancellation, maximum, second read and transfer owner. No source, flag or command in the shipping CLI changed.

Before timing, the generated byte comparison checked every accepted byte and the unchanged source on both binaries. At 96000 Hz use 1, 2, 3, 31, 32, 33, 4095, 4096, 4097, 8191, 8192, 8193 and 16387 stereo frames at each of 24 and 32 bits. Shift valid signed 24-bit words left by eight for the simulated endpoint. Compare the entire final block even when one frame remains. All 26 cases, 12 preview peaks, 36 exact markers and 64 one-bit changes passed in each run. Only the linked or preloaded test boundaries saw transfers. The host had no accessible sound devices.

Work from base `7567e2047e2f47ea721cf168c69e0dc72dfaf24c` with the test edits present. The working [input digest](../progress.md#inputs-and-offline-verification) was `5b7cc5dbaee72cff9d60e6063afbcf7c60a0f04fe02d8b7489e3cba6432a9f41`, including pending package tests. Under the [same conditions](#conditions), run separately with no concurrent suite. The host has other workloads. The two executions used the same SHA-256 identifiers.

| Input | SHA-256 |
| --- | --- |
| CLI control | `716196a7942e0a3c1c3ece664708ddb3ff7d3e0522abfd1ffe527095b430cce8` |
| Block trial | `aef80c4e9d684ed34e3f8e91973283e73c70a595e98a0bca1a487e2400e395c5` |
| PCM and memory probe | `406fd57b1d6d9842a2a9ae878b32336255d933e7d789344478d58b0abd58f8d0` |
| Simulated control | `6d7a7418cc8e6bf47cb40c27889fed55a4bbd7099e2ed449da4fbab5cc51d886` |
| Faults | `dd24af6f57dedbd06f54c6cee3e0a8d9d5960085561595b5281f04e0891087ae` |

```sh
python3 -B tests/reader_cost.py --bulk --runs 30
python3 -B tests/reader_cost.py --bulk --refusals --runs 30
```

### Successful inputs

| Case | Median CPU | Δ CPU interval | p95 elapsed | Max elapsed | Max KiB | Failed cost checks |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| startup | 1.1150 / 1.1225 | +0.0050 (-0.0580 to +0.0410) | 2.6144 / 2.3020 | 4.9825 / 2.4855 | 2812 / 2808 | none |
| one | 1.1805 / 1.1575 | +0.0000 (-0.0500 to +0.0310) | 1.6835 / 2.2546 | 1.6837 / 2.7266 | 3004 / 3004 | p95 |
| tail | 1.1995 / 1.1980 | -0.0015 (-0.0410 to +0.0590) | 1.6362 / 1.7649 | 1.8543 / 1.8214 | 3060 / 3096 | none |
| second | 2.3350 / 2.4665 | +0.1930 (+0.1420 to +0.2390) | 3.4894 / 3.8162 | 3.5761 / 3.8597 | 3404 / 3436 | CPU |
| silence | 19.5730 / 19.7865 | +0.1155 (-0.4830 to +0.3970) | 33.1177 / 21.7945 | 36.4275 / 40.0160 | 10524 / 10564 | none |
| full | 36.5105 / 39.4620 | +7.6730 (+5.6510 to +8.5300) | 42.2615 / 48.6656 | 172.1914 / 52.1234 | 10524 / 10564 | CPU, p95 |
| prefix | 21.2940 / 19.9830 | -0.0595 (-0.3170 to +0.2860) | 24.4061 / 24.0243 | 24.8501 / 24.4388 | 6756 / 6760 | none |
| wide24 | 39.4695 / 45.5225 | +5.9300 (+5.5580 to +6.4170) | 45.9102 / 51.8309 | 52.2359 / 53.4988 | 10532 / 10564 | CPU, p95 |
| status none | 2.2500 / 2.2860 | +0.0245 (-0.0510 to +0.1100) | 4.4253 / 4.2946 | 5.3246 / 9.7958 | 3648 / 3632 | none |
| duplex short | 9.9980 / 9.3930 | +0.2155 (-0.2330 to +0.5930) | 15.0274 / 16.1994 | 15.9709 / 16.2663 | 4068 / 4068 | CPU |
| duplex period | 9.0495 / 9.0255 | -0.0610 (-0.2450 to +0.0930) | 11.0738 / 11.1422 | 13.0618 / 11.2933 | 4068 / 4064 | none |
| preview24 none | 15.4030 / 20.7970 | +6.2265 (+5.4020 to +6.8200) | 21.3587 / 29.7961 | 22.4148 / 30.2728 | 11420 / 11452 | CPU, p95 |
| program16 short | 59.9385 / 57.3690 | -1.6830 (-2.7910 to -0.8260) | 67.7173 / 67.8220 | 71.7008 / 87.4534 | 7812 / 7828 | none |
| program16 period | 25.3225 / 22.9730 | -2.4340 (-3.4420 to -1.1720) | 31.3834 / 30.2177 | 36.4729 / 34.2284 | 7808 / 7808 | none |
| program24 short | 46.3535 / 55.5300 | +7.1290 (+5.9750 to +7.7680) | 68.1586 / 74.2730 | 70.0128 / 74.5138 | 11572 / 11568 | CPU |
| program24 period | 23.3835 / 29.7020 | +6.4195 (+6.1190 to +6.7400) | 39.7693 / 44.4008 | 40.0573 / 45.6539 | 11572 / 11592 | CPU, p95 |
| program32 short | 51.6845 / 48.9895 | +6.2230 (+5.4220 to +8.0010) | 69.1671 / 77.9084 | 69.5798 / 78.6276 | 11588 / 11596 | CPU, p95 |
| program32 period | 23.1025 / 29.3115 | +6.0400 (+5.8000 to +6.8020) | 24.5332 / 30.6384 | 24.7580 / 30.8671 | 11568 / 11588 | CPU, p95 |

### Refused inputs

| Case | Median CPU | Δ CPU interval | p95 elapsed | Max elapsed | Max KiB | Median minor faults | Failed cost checks |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| size | 1.4140 / 1.4285 | +0.0045 (-0.0040 to +0.0370) | 2.9250 / 2.8516 | 2.9403 / 2.8864 | 2932 / 2900 | 111.0 / 111.0 | none |
| head | 1.5260 / 1.5295 | +0.0110 (-0.0080 to +0.0400) | 2.9620 / 4.8595 | 2.9735 / 6.0797 | 3032 / 3056 | 121.0 / 129.0 | p95 |
| last | 15.6375 / 21.7600 | +6.1610 (+6.0820 to +6.2890) | 29.5999 / 36.1870 | 30.1057 / 37.1969 | 10532 / 10556 | 1994.0 / 2001.0 | CPU, p95 |
| marker | 1.4850 / 1.4585 | +0.0155 (-0.0090 to +0.0390) | 1.8790 / 1.8771 | 2.9669 / 1.9978 | 3032 / 3052 | 121.0 / 129.0 | none |
| io | 1.2365 / 1.2300 | +0.0005 (-0.0490 to +0.0220) | 1.8068 / 1.6111 | 1.9969 / 1.9183 | 2960 / 2996 | 121.0 / 129.0 | none |
| interrupt | 1.3020 / 1.4040 | +0.0700 (+0.0420 to +0.1130) | 2.1189 / 2.1710 | 2.1481 / 2.2411 | 3084 / 3116 | 134.0 / 143.5 | CPU |
| calculation | 10.3780 / 16.6170 | +6.2420 (+6.1180 to +6.3840) | 11.2627 / 18.9023 | 13.2859 / 19.9862 | 10556 / 10588 | 2002.0 / 2010.0 | CPU, p95 |
| swap | 10.0370 / 16.2640 | +6.2565 (+6.1380 to +6.3640) | 10.9310 / 17.6709 | 13.0823 / 22.0141 | 10492 / 10516 | 2000.5 / 2008.0 | CPU, p95 |

Across 780 measured pairs, 10 successful workloads and 5 refusals missed at least one [bound](native-cost.md#scalar-trial-conditions). The ten-second 24-bit preview added 6.2265 ms paired median CPU. Maximum 24-bit analysis added 5.9300 ms. A bad first word raised observed maximum memory from 3032 to 3056 KiB, within tolerance, but elapsed p95 rose from 2.9620 to 4.8595 ms. A bad final word cost an additional 6.1610 ms median CPU. These are whole-process differences on a loaded host. They do not attribute every change to copying. The CPU intervals for the two target workloads already disqualified this trial. No 100-pair confirmation or production substitution followed.

## Signed 24-bit range and carrier order

**Plan fixed before timing.** In a valid sign-extended S24_IN32_LE word the high byte can only be 00 or FF. The two aligned raw carrier preambles have high bytes 4E and 1F. Neither can possibly be a valid signed word. An invalid word must still fail before alignment or use in a peak. A preamble anywhere in that same chunk takes precedence over a different sign error, while a bad word in an earlier chunk keeps its original error.

Test an initial wide reader that uses the existing signed range check on every S24 word and searches that whole original chunk for a raw marker only on a range failure. Scan other formats as before. The recheck must continue comparing all reviewed words, and no invalid snapshot can enter analysis or transfer. Leave the original errors, cancellation points, output limits, unaligned handling, narrow and S32 interpretation, frame bounds and immutable source rules intact. The preamble predicate must stay exactly as reviewed. A new predicate or format would need a new proof.

Compare against the original executable with the same conditions as [the earlier trials](#conditions). Require every previously checked input, 26 extra full-byte comparisons and exact rejection priority on both byte orders and either side of a chunk boundary. Keep two warm-up pairs and 30 measured pairs on each of the 18 successful and eight refused workloads. Repeat with 100 new pairs only after passing all [existing bounds](native-cost.md#scalar-trial-conditions). A failed result stays in the evidence.

### Range comparison

The first two [tests](../../../tests/cpu_tests.py) exited 2 on the unknown `--defer24` option. The [temporary substitution](../../../tests/reader_cost.py) passed the 26 wide-file comparisons above, 12 peaks and the original 36 exact and 64 near-marker checks. Both executions also checked 32 same-chunk and 16 later-chunk mixed errors, 64 one-bit changes in signed inputs and four valid sign extensions. These counts cover both byte orders. A raw marker later in a malformed chunk still produces the original carrier error. No such chunk reaches a simulated transfer.

Run on `c2af919f7446ff9973ee09385fc1db83e4ad041d` with the trial edits and pending peak and spectrum tests. The [input digest](../progress.md#inputs-and-offline-verification) was `d7983f859bd4d15e43f8557ddfd7b9800e011e5ef25f6ebd0f7234903adffc61` before and after. Both runs used the same executables and preloaded boundaries as the [block trial](#copying-validated-blocks) except for the new candidate, SHA-256 `7f5a770d488605865402435225a762275676b4cdeb932b06511510d88c3bb91e`. The host was shared. No project suite ran concurrently.

```sh
python3 -B tests/cpu_tests.py -v CpuAudit.test_signed_range_comparison CpuAudit.test_signed_range_refusals
python3 -B tests/reader_cost.py --defer24 --runs 30
python3 -B tests/reader_cost.py --defer24 --refusals --runs 30
```

Each pair shows original / trial. Times in ms. Δ CPU reports the paired median and ordered differences 10 and 21, with the [same limits](#conditions) as above.

### Accepted range inputs

| Case | Median CPU | Δ CPU interval | p95 elapsed | Max elapsed | Max KiB | Failed cost checks |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| startup | 0.7930 / 0.8030 | +0.0025 (-0.0210 to +0.0190) | 1.1558 / 1.1154 | 1.1658 / 2.0148 | 2836 / 2800 | none |
| one | 0.8555 / 0.8985 | +0.0385 (+0.0070 to +0.0670) | 1.1741 / 1.2175 | 1.3083 / 1.4854 | 3032 / 3000 | CPU |
| tail | 1.1500 / 1.1575 | +0.0125 (-0.0030 to +0.0710) | 1.7008 / 1.7496 | 1.8448 / 1.7505 | 3096 / 3064 | CPU |
| second | 2.1365 / 2.0690 | -0.0020 (-0.0720 to +0.0110) | 2.6744 / 2.6367 | 3.0637 / 3.0443 | 3440 / 3396 | none |
| silence | 19.1130 / 19.1600 | +0.3980 (-0.1390 to +0.8100) | 24.2619 / 25.8622 | 30.8393 / 32.4799 | 10576 / 10532 | none |
| full | 24.9285 / 25.4180 | +0.4070 (-0.6300 to +0.6290) | 38.0258 / 37.4487 | 50.4878 / 38.5499 | 10560 / 10540 | none |
| prefix | 15.9870 / 17.6620 | +0.0525 (-0.4010 to +1.5080) | 23.0929 / 23.7667 | 23.4594 / 26.7974 | 6808 / 6764 | CPU |
| wide24 | 25.7820 / 24.9440 | -0.3740 (-1.2690 to +0.0280) | 32.9757 / 29.1850 | 35.9366 / 32.3765 | 10568 / 10528 | CPU |
| status none | 1.2525 / 1.2795 | +0.0115 (-0.0190 to +0.0420) | 1.8770 / 2.1595 | 2.1173 / 2.2198 | 3648 / 3636 | none |
| duplex short | 6.4615 / 6.6570 | +0.1610 (+0.0030 to +0.6550) | 17.3925 / 103.2912 | 101.6154 / 197.9699 | 4064 / 4064 | CPU, p95 |
| duplex period | 5.4270 / 5.4795 | +0.0320 (-0.0510 to +0.2630) | 7.9173 / 7.3769 | 32.3749 / 12.4949 | 4092 / 4064 | none |
| preview24 none | 11.6830 / 11.4765 | -0.1290 (-0.5580 to +0.5170) | 14.0162 / 15.1464 | 15.2311 / 17.5155 | 11408 / 11424 | CPU |
| program16 short | 38.9630 / 39.1715 | -0.0360 (-1.6200 to +0.8080) | 45.8721 / 48.6115 | 49.2217 / 52.2131 | 7796 / 7808 | none |
| program16 period | 20.3885 / 20.5685 | +0.5445 (-0.2050 to +1.4380) | 31.1288 / 30.1022 | 31.4610 / 30.2482 | 7808 / 7808 | CPU |
| program24 short | 43.5040 / 43.3420 | +0.2430 (-0.0710 to +1.8680) | 65.8255 / 67.6284 | 257.2612 / 128.7332 | 11572 / 11572 | none |
| program24 period | 24.7070 / 24.4655 | +0.2490 (-0.7190 to +0.7400) | 38.8932 / 47.6823 | 39.8321 / 51.5566 | 11572 / 11572 | p95 |
| program32 short | 42.2420 / 42.8135 | +0.3290 (-0.6350 to +0.8900) | 67.2352 / 66.5911 | 71.5451 / 67.4752 | 11560 / 11572 | none |
| program32 period | 21.7475 / 22.3765 | +0.5720 (+0.2070 to +0.8620) | 75.7396 / 71.0321 | 254.8344 / 200.1502 | 11568 / 11568 | none |

### Refused range inputs

| Case | Median CPU | Δ CPU interval | p95 elapsed | Max elapsed | Max KiB | Median minor faults | Failed cost checks |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| size | 1.1175 / 1.1285 | +0.0020 (-0.0510 to +0.0650) | 2.4786 / 2.4814 | 2.5832 / 2.4947 | 2980 / 2932 | 111.0 / 111.0 | CPU |
| head | 1.6000 / 1.6445 | +0.0375 (+0.0120 to +0.0880) | 4.0617 / 4.5072 | 9.3221 / 10.8006 | 3044 / 3024 | 121.0 / 121.5 | CPU, p95 |
| last | 14.5530 / 13.8020 | +0.0070 (-0.8690 to +0.8130) | 17.1502 / 17.8741 | 18.4961 / 18.3164 | 10540 / 10524 | 1994.0 / 1994.0 | CPU |
| marker | 1.5195 / 1.5485 | +0.0075 (-0.0220 to +0.0640) | 3.2918 / 3.4294 | 4.0628 / 3.6194 | 3064 / 3036 | 121.0 / 121.0 | none |
| io | 1.4820 / 1.5225 | +0.0990 (-0.0330 to +0.1610) | 3.9513 / 5.0252 | 5.1713 / 5.1088 | 3008 / 2964 | 120.0 / 122.0 | CPU, p95 |
| interrupt | 1.4355 / 1.4960 | +0.0375 (-0.0060 to +0.1280) | 2.7293 / 2.9787 | 2.7480 / 3.0115 | 3132 / 3084 | 135.0 / 135.5 | CPU |
| calculation | 10.3760 / 10.1440 | -0.2785 (-0.4850 to -0.1190) | 16.1510 / 12.0608 | 16.6809 / 16.9118 | 10616 / 10552 | 2001.5 / 2002.0 | none |
| swap | 11.2645 / 10.4475 | -0.4240 (-1.8860 to -0.0830) | 16.2547 / 14.4719 | 16.3593 / 16.2594 | 10540 / 10484 | 2000.5 / 2001.0 | none |

**Keep the reference.** Across 780 measured pairs, 8 successful and 5 refused workloads missed one or more cost checks. The paired CPU median difference for preview was −0.1290 ms, with an upper difference of +0.5170 ms against the required −0.25 ms. Maximum signed 24-bit analysis had an upper difference of +0.0280 ms against zero. The first invalid word missed CPU and elapsed limits. The single major fault occurred on the first measured trial during calculation cancellation. Retain that observation. No result establishes its cause. No 100-pair repetition or change to the shipping reader followed.

## Reproduction and limits

The [input digest command](../progress.md#inputs-and-offline-verification) includes tests. The stage comparison used `caa86eec5bc39d3153e6c4580487a2e0827f1ab0cb1c91da8c12735daa03b143`, the indexed initial and repeat runs used `fbc189ed34cc75ad3bbfcfd4e2e9b50e44f13310f498a9eedbf59edbf6ede242` and the indexed refusals used `cbd0522cd02214ed73ddbeb6050e38008092a5b4274bb143dc27159357ea4fb3`. The two chunk comparisons used `ffa2dad32850de2fb9a1449ada3acda4baf94b4556b6239fd7fe97230083b9da`. Later checks did not change the measured CLI or earlier trial source substitutions. No raw test audio, paths to private media or generated binaries are included in the distribution.

| Executable or boundary | SHA-256 |
| --- | --- |
| CLI control | `716196a7942e0a3c1c3ece664708ddb3ff7d3e0522abfd1ffe527095b430cce8` |
| Stage measurements | `0be719b0652d24939c113e71e62603fbaf30cedbdd2c96c0d0866bbe0d7348a4` |
| Indexed | `a79772ebfc5ae9cbb89ee128aa4b5c5f6dc0e89e8471ec4bfc6cadfb44818e3e` |
| Chunk | `d360f9b25b1b082659d15ab1f4e22ad7a91984138bc7e2855c730ca88dd1ccd7` |
| PCM and memory probe | `fb35e4d4d729c857991fd852b56e0d785a7ef13288ea0ea803a87b21580c592f` |
| Faults | `dd24af6f57dedbd06f54c6cee3e0a8d9d5960085561595b5281f04e0891087ae` |

The following totals are across both arms excluding warm-ups. The start is UTC before the measured workloads, including warm-ups. Load is the one-minute host load before and after. Switches are voluntary / involuntary.

| Run | Start | Load | Pairs | Minor faults | Major faults | Switches |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| stages | 06:20:11 | 3.43 → 3.59 | 360 | 980473 | 0 | 720 / 374 |
| index | 06:21:21 | 3.81 → 3.93 | 540 | 1226343 | 0 | 1094 / 577 |
| confirm | 06:22:01 | 3.88 → 3.49 | 1800 | 4087861 | 0 | 3613 / 1541 |
| reject | 06:24:03 | 3.96 → 3.96 | 240 | 399885 | 0 | 487 / 145 |
| chunk | 06:25:52 | 4.07 → 3.84 | 540 | 1226493 | 0 | 1084 / 452 |
| chunk-bad | 06:26:25 | 3.88 → 3.81 | 240 | 396284 | 0 | 480 / 133 |
| bulk | 07:20:00 | 9.62 → 10.29 | 540 | 1228460 | 0 | 1086 / 2622 |
| bulk-bad | 07:20:49 | 10.36 → 10.25 | 240 | 397907 | 0 | 483 / 318 |
| defer24 | 08:05:10 | 8.70 → 9.45 | 540 | 1226310 | 0 | 1116 / 620 |
| defer24-bad | 08:05:55 | 10.09 → 10.24 | 240 | 396348 | 1 | 476 / 712 |

| Local numeric report | SHA-256 |
| --- | --- |
| `build/reader-stages-c45ae497-03b0-40d2-955e-2ea2a98ea3fe.json` | `e5b8aeea0003da8f06c819e59c7916c37d71ab8d9d25eb2ada3d6d337381c264` |
| `build/reader-index-aa570147-04d2-4bf4-b92b-fda3b11613fb.json` | `84c9bb2ec0d21798dc9d04f7fb691ca0c8aded3ebbc3047e8cfc4d41ff2c6ed5` |
| `build/reader-confirm-9dadebd0-3f1f-47e6-a95b-b5ecdbeb43eb.json` | `565b71534c70744680c81c6f1737335a691d8000d3d0d8573dcee7b9a27736d2` |
| `build/reader-reject-c230dbf5-92a7-461b-b155-4ef085cb1f27.json` | `66aa8f06d4f26405d981034bab0574d07e4b17614d0c0bb143c7eaa7c90fff91` |
| `build/reader-chunk-87a5979d-f1de-4bdc-ba49-fb0bbe7b330b.json` | `f735919950a88675d2bd0c02fd8e65f51ee1a85fa11258f03a12e82198527d01` |
| `build/reader-chunk-bad-03e98f58-3cfa-4fd9-9b5e-e2128bf6cd2a.json` | `58a6588100e8be38a4800151f220a151c0f6a1ef8160023dedad70aa597ee620` |
| `build/reader-bulk-a6c33571-6525-4900-ae37-82b675fc8b06.json` | `9e03172b04d86d63332d2fc42df051ec0d32bc7b460324d732f4464697640a42` |
| `build/reader-bulk-bad-68994736-5913-468f-b743-5f88c7e8ad16.json` | `0409ccba1c78d45aa1494d5a720e27af78968f2dde6f1d30d4f0cb48867f3074` |
| `build/reader-defer24-e80674ef-da69-4b77-9e6a-e7ae97190211.json` | `3e6b6bf8ebe5a0e1bd264a99f63cd589c2b197bf6b4d79374720a03d6caf62bb` |
| `build/reader-defer24-bad-f89eac04-3526-43bc-8c45-4d3375a2517a.json` | `0f22e983202984d803c41680a019af6769600d6844bf0371c5b76c6d8aa765a7` |
