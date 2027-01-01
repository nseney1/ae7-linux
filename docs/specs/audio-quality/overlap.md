# When the canceller cannot see overlap labels

## Question and prior evidence

**2027-01-01 UTC, Q14 and Q15.** The [known-clock study](echo.md) froze changes using explicit overlap labels. What can a decision using only a render reference and a microphone input do on generated controls? Separate the unprocessed comparison, a label-informed baseline and a blind candidate. Keep this trial outside the CLI and all packages. No sound input, playback, real room signal, voice, private media, saved result samples or external data are authorized.

[Iqbal, Stokes and Grant](https://www.microsoft.com/en-us/research/publication/normalized-double-talk-detection-based-on-microphone-and-aec-error-cross-correlation/) at ICME 2007 investigated correlations involving the microphone and cancellation error as well as path tracking. The [university record](https://scholarsmine.mst.edu/ele_comeng_facwork/1780/) identifies DOI 10.1109/ICME.2007.4284661. Neither record listed an applicable correction on this date. IEEE reserves rights. This is a different original test using lagged input correlation. No paper content, recordings, implementation or published score is included. The [ITU register](https://www.itu.int/rec/T-REC-P.835/en) still lists the July 2026 subjective methodology for noise suppression in force. No listener test or speech-quality score follows from integer error on synthetic data.

## Protocol before implementation

Use only two synthetic files inside a temporary directory. A signed stereo 16-bit frame in `source` holds the far reference x and microphone value y. The same format in `oracle` holds the clean near component v and known echo h. Preserve every byte. The blind program must finish every estimate and update **before reading the oracle**. Do not pass a seed, case name, label, true path, level or change position to the decision. Delay scoring until the blind result is fixed. Use the same two files and the same clock, route, permission and source guards for each policy. An explicit label control may read the oracle before adaptation. Output only aggregate numbers with retention and qualification false. Refuse consent withdrawal, retention, a missing reference, timing and identity faults, invalid samples and failed output.

Use 48000 frames/s. Select W of 1024 or 32768, for 6W+37 frames. First W near only, next 2W training, 2W challenge, W recovery, then a 37-frame final block. Begin the event 13 frames into the challenge and stop seven frames before its end. Use seeds 103 and 271 only for development. Hold back 911, 1237, 2027 and 4099 until the rule is fixed. Use independent seeded binary values for the far and near sources. With x = ±1 after the first W, the baseline path is 2048 × x delayed three frames.

* **Clean and independent.** Include an unchanged far-only challenge and independent near values of ±1536 or ±128 counts.
* **Indistinguishable inputs.** In one scene increase the echo coefficient by 1024 during the event. In the other scene leave the path unchanged and add 1024 times the same delayed x to v during the event. Require the entire observed file to be identical. In the first scene training can track a change. In the second, learning the same term subtracts the desired near signal. A decision based on x and y alone cannot know which physical explanation is true.
* **Other failures.** Add a delayed second echo, independent noise, clipping, missing samples and an ambiguous periodic far sequence as separate controls. Never silently repair the reference or fall back to an inferred clock.

Compare complete blocks of 128 frames, giving at most 127 frames of future context within a block. Never train on the final partial block. Require all 32 delayed far rows to contain only ±1 throughout an eligible block. For the blind candidate, let C be the largest absolute dot product of the block's y with each such row. Require a unique maximum, nonzero y energy E and `16 × C² ≥ 15 × 128 × E`. The label control may learn only when the entire block is clean, has no near source and is eligible. Predict before updating. Use the exact same fixed-point 32-tap rule as the known-clock trial. Neither controller is given a path-change reset. The dry control always returns the original y to the scorer.

Report mistaken updates in near and corrupted frames separately, rejection of clean training opportunities, energy of the echo left after subtracting the prediction, error against v during near activity, signed error correlation with v and changes to clean near-only frames. Verify every integer statistic independently. Require paired scenes to give the same blind output and update decisions with only their scoring reference changed. Withhold acceptance on any update during near activity or corruption, any changed clean near-only frame, less than 90% use of clean far-only opportunities, error above 1% of near energy during overlap or residual echo above 1% of echo energy during recovery. Treat these as engineering stress criteria for this generated trial. Never infer perceptual thresholds. Preserve failed scenes and keep the dry comparison.

Measure process costs against matched dry and label controls with 30 alternating pairs per case after two warm-up pairs. Record tail, memory, input verification and interruption costs. A faster failed decision is still a failure. Require explicit separate authority and appropriate material for speech, listening or hardware tests.

## Held-out result on 2027-01-01 UTC

**Reject the blind decision.** On the four held-out seeds it failed at least one criterion in 24 of 40 trials. It learned through every weak or aligned near event and every noise or clipping event. It also discarded useful training when a second reflection appeared. The periodic stimulus gave tied delays and no updates. No change to clean near-only input appeared. These results are specific to this generated model and its fixed thresholds.

The first paired-input [test](../../../tests/overlap.py) failed on the earlier generator's unsupported request. The [new disposable program](../../../tests/overlap.blood.in) passed all 60 development checks against a Python model using linear histories and integer sums. The missing-reference test produced a final-position withdrawal refusal before the missing-file error for dry and blind. The label control failed on the missing reference first. Every policy refused withdrawn permission, invalid timing and changed route or source. The fixture checks the reference once when it reads the file. It supplies no live timing or consent guarantee.

The [separate runner](../../../tests/overlap_cost.py) was initially missing. It now checks all 120 held-out results exactly. Each has 6181 frames. The two scenes `change` and `aligned` have the same observed bytes and different scoring references for each seed. The blind update counts, sums of update positions, output sums, output energies and prediction energies agree across the pair in every window. Yet the challenge error against the wanted near signal in `aligned` was 95.79307% of its energy. The negative cross term is consistent with subtracting that signal. The decision sees no identifying information about the cause of this change. Choosing the opposite rule would leave the same term as echo in the path-change case.

The label control had no mistaken updates. It failed four recovery tests, all after a second echo path. The dry reference is the original microphone value. It failed the training and residual criteria by construction in all 40 trials. These criteria measure the requested cancellation task. They cannot establish that altering the dry reference improves a listener's experience.

### Scores

Each row pools the four held-out seeds. Updates count individual frames across all windows, including zero steps. The rejection fraction includes partial blocks and the first incomplete history. An opportunity is a clean far-only frame. Challenge near error and signed cross term are percentages of near energy over near-active frames. Challenge and recovery echo errors are percentages of known echo energy over each complete scoring interval. Sum numerators and denominators before dividing. A dash marks a zero denominator. The last column counts individual trials with any failed criterion. Raw results keep every window and every miss.

| Policy | Scene | Near updates | Damaged updates | Rejected / opportunities | Near error % | Cross % | Echo error % | Recovery % | Failed |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| dry | clean | 0 | 0 | 20628 / 20628 | — | — | 100.00000 | 100.00000 | 4 |
| dry | independent | 0 | 0 | 12516 / 12516 | 177.77778 | 2.03813 | 100.00000 | 100.00000 | 4 |
| dry | weak | 0 | 0 | 12516 / 12516 | 25600.00000 | 24.45759 | 100.00000 | 100.00000 | 4 |
| dry | aligned | 0 | 0 | 12516 / 12516 | 400.00000 | 200.00000 | 100.00000 | 100.00000 | 4 |
| dry | change | 0 | 0 | 20628 / 20628 | — | — | 100.00000 | 100.00000 | 4 |
| dry | multiple | 0 | 0 | 20628 / 20628 | — | — | 100.00000 | 100.00000 | 4 |
| dry | noise | 0 | 0 | 12516 / 12516 | — | — | 100.00000 | 100.00000 | 4 |
| dry | clip | 0 | 0 | 12516 / 12516 | — | — | 100.00000 | 100.00000 | 4 |
| dry | gap | 0 | 0 | 20564 / 20564 | — | — | 100.00000 | 100.00000 | 4 |
| dry | periodic | 0 | 0 | 20628 / 20628 | — | — | 100.00000 | 100.00000 | 4 |
| labels | clean | 0 | 0 | 660 / 20628 | — | — | 0.00000 | 0.00000 | 0 |
| labels | independent | 0 | 0 | 740 / 12516 | 0.00000 | 0.00000 | 0.00000 | 0.00000 | 0 |
| labels | weak | 0 | 0 | 740 / 12516 | 0.00000 | 0.00000 | 0.00000 | 0.00000 | 0 |
| labels | aligned | 0 | 0 | 740 / 12516 | 0.00000 | 0.00000 | 0.00000 | 0.00000 | 0 |
| labels | change | 0 | 0 | 660 / 20628 | — | — | 0.26913 | 0.87879 | 0 |
| labels | multiple | 0 | 0 | 660 / 20628 | — | — | 0.86456 | 1.99710 | 4 |
| labels | noise | 0 | 0 | 740 / 12516 | — | — | 0.00000 | 0.00000 | 0 |
| labels | clip | 0 | 0 | 740 / 12516 | — | — | 0.00000 | 0.00000 | 0 |
| labels | gap | 0 | 0 | 1108 / 20564 | — | — | 0.00000 | 0.00000 | 0 |
| labels | periodic | 0 | 0 | 660 / 20628 | — | — | 0.00000 | 0.00000 | 0 |
| blind | clean | 0 | 0 | 660 / 20628 | — | — | 0.00000 | 0.00000 | 0 |
| blind | independent | 0 | 0 | 740 / 12516 | 0.00000 | 0.00000 | 0.00000 | 0.00000 | 0 |
| blind | weak | 8112 | 0 | 660 / 12516 | 32.99754 | -0.39592 | 0.12797 | 0.00401 | 4 |
| blind | aligned | 8112 | 0 | 660 / 12516 | 95.79307 | -96.84457 | 23.79580 | 0.87879 | 4 |
| blind | change | 0 | 0 | 660 / 20628 | — | — | 0.26913 | 0.87879 | 0 |
| blind | multiple | 0 | 0 | 8852 / 20628 | — | — | 35.79947 | 0.00000 | 4 |
| blind | noise | 0 | 8112 | 660 / 12516 | — | — | 0.51180 | 0.01601 | 4 |
| blind | clip | 0 | 8112 | 660 / 12516 | — | — | 4.55470 | 0.16821 | 4 |
| blind | gap | 0 | 0 | 1108 / 20564 | — | — | 0.00000 | 0.00000 | 0 |
| blind | periodic | 0 | 0 | 20628 / 20628 | — | — | 100.00000 | 100.00000 | 4 |

### Identity

Use base `e03ba82a82fb43efb28c2aa6da0de7f974102e41` with the file transform, filter, echo and linked review work in progress. The working [input digest](../progress.md#inputs-and-offline-verification) for the held-out report was `e3c64684790b65c7fe6a580e0ff5247672a538a92c8943afd1b1b20873a159d5`. At 08:45:39–08:45:44 UTC `build/overlap-held-7341d9b9-4821-4324-a1a9-28f24ef29e71.json` had SHA-256 `a3413a610529d3676a90c7d20668587c2fd3e4acc803e8864c380506923544f1`. All three completed runs used executable SHA-256 `0bf0ea0e48a9355c09fd9b360b616836d8cb11db77a0fa2962c0ad48d0eeb69b`. These hashes identify local generated evidence. They confer no permission for collection or release.

## Timing checks

The first multi-case invocation failed `unexpected interruption` after the short workload. A measurement profile from that case remained in the next interruption directory. Reproducing the two cases together failed, while all the separate long cases returned the expected signal and error. Each workload now has a new temporary directory. At interruption the two inputs must be the only files and unchanged. During timed comparisons the only extra file is the memory profile. The two-case regression passed with both controls. The working input digest for these repeats was `deee60855da82c03becb308daf156abfd11c028359a3359366b1bb83e4a3c835`. No detector or threshold changed.

Use seed 911. Compare the same blind answer to dry, then to labels. The short input is the independent case at W = 1024 and matches the held-out input hashes and answers. The other ten cases use W = 32768. Every input hash, blind summary and failure list agreed between runs. Both sizes rejected the same six kinds of scenes. Compare within pairs only. These timing repetitions are dependent observations on fixed data.

Each cost run includes 44 separate interruption checks outside timing. At the 41st poll, SIGINT cancels during block processing for the short input and while reading for the long input. At emission it terminates the process before any result. The timed process includes reading, scoring, program startup, output and shutdown. Input generation, construction of independent answers, interruption trials and checks of the returned line are outside the interval. Use the [file experiment's conditions and table conventions](file-spectrum.md#results-on-2027-01-01-utc). No other project suite ran concurrently. The shared host varied considerably between repeats.

### Dry and blind

**08:48:15–08:49:12 UTC.** 330 measured pairs. 59,178,930 input frames per arm. One-minute host load 13.05 → 14.78. Both arms together recorded 530425 minor and 1 major faults, 664 voluntary and 4505 involuntary switches. Values below are dry / blind. Retained local report `build/echo-dry-802d0c92-9fcf-42d2-b8b8-56073a04bdfa.json`, SHA-256 `f6ca3c3729b428dbdc1acd47c6201d5303a02d77072e44749fc18cbcf7961288`.

| Case | Frames | CPU | Δ CPU (interval) | CPU MAD | Elapsed | p95 | Maximum | Max KiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| short | 6181 | 1.6690 / 3.2900 | +1.6110 (+1.5390 to +1.6220) | 0.0365 / 0.0740 | 1.9422 / 3.5552 | 3.3017 / 4.8134 | 4.9564 / 5.1043 | 2692 / 2692 |
| clean | 196645 | 14.2500 / 70.6115 | +55.9460 (+43.4770 to +57.6410) | 1.5350 / 2.7905 | 15.1919 / 72.0592 | 17.1888 / 76.2064 | 17.8151 / 91.2909 | 5668 / 5668 |
| independent | 196645 | 9.6610 / 36.6815 | +27.0225 (+26.2750 to +28.7490) | 0.2320 / 1.0775 | 9.8559 / 36.8935 | 15.8307 / 57.7157 | 16.0324 / 60.2816 | 5668 / 5668 |
| weak | 196645 | 15.0895 / 69.1195 | +53.6000 (+52.4110 to +57.0170) | 1.0045 / 4.2775 | 15.5441 / 71.0003 | 18.6864 / 80.3723 | 19.5501 / 81.8141 | 5668 / 5668 |
| aligned | 196645 | 14.5465 / 71.4040 | +57.1205 (+43.4070 to +58.5020) | 1.5125 / 4.3520 | 15.8464 / 73.8463 | 20.4077 / 92.9714 | 20.8409 / 96.8856 | 5668 / 5668 |
| change | 196645 | 15.7975 / 62.1245 | +47.6410 (+41.3520 to +54.2000) | 0.2455 / 7.8500 | 17.3652 / 69.6618 | 24.7585 / 79.1679 | 27.9846 / 97.1916 | 5668 / 5668 |
| multiple | 196645 | 12.5645 / 49.0575 | +36.7700 (+31.2310 to +44.2030) | 2.3635 / 8.9395 | 12.8518 / 50.3943 | 18.8988 / 68.9368 | 19.4712 / 69.3442 | 5668 / 5668 |
| noise | 196645 | 14.4555 / 69.3890 | +55.8760 (+49.8780 to +58.1650) | 0.9860 / 3.4110 | 15.1350 / 72.0610 | 18.2311 / 80.4974 | 21.2761 / 89.6521 | 5668 / 5668 |
| clip | 196645 | 14.7340 / 68.6740 | +54.4045 (+44.3420 to +57.0000) | 0.8665 / 6.1265 | 15.1827 / 70.3052 | 18.2712 / 76.6477 | 19.1430 / 77.9462 | 5668 / 5668 |
| gap | 196645 | 11.6045 / 50.9145 | +38.0725 (+33.3060 to +51.7360) | 1.5510 / 9.7010 | 11.8881 / 51.8629 | 17.6613 / 77.7063 | 22.6437 / 81.4662 | 5668 / 5668 |
| periodic | 196645 | 9.5400 / 29.3635 | +19.5795 (+19.3210 to +20.5320) | 0.1745 / 0.5960 | 9.7457 / 29.5598 | 12.0019 / 47.4117 | 15.5246 / 52.1365 | 5668 / 5668 |

### Labels and blind

**08:49:18–08:50:21 UTC.** 330 measured pairs. 59,178,930 input frames per arm. One-minute host load 14.80 → 12.99. Both arms together recorded 529138 minor and 1 major faults, 666 voluntary and 3610 involuntary switches. Values below are labels / blind. Retained local report `build/echo-labels-0b586ef5-7faa-421d-8b2b-b302d64f9c7e.json`, SHA-256 `dd2a3a9a5515a9547e7aae5ae502cc956b77e5f307ae21781966eb9c5b45ac03`.

| Case | Frames | CPU | Δ CPU (interval) | CPU MAD | Elapsed | p95 | Maximum | Max KiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| short | 6181 | 2.6620 / 3.1765 | +0.4575 (+0.3530 to +0.5150) | 0.2120 / 0.2000 | 2.8434 / 3.3739 | 3.1434 / 3.6982 | 3.6056 / 4.7148 | 2676 / 2692 |
| clean | 196645 | 57.6550 / 71.4685 | +14.3635 (+9.0790 to +15.8050) | 1.0765 / 4.0410 | 58.0853 / 72.7878 | 62.3294 / 77.1170 | 67.2473 / 78.4245 | 5652 / 5668 |
| independent | 196645 | 48.0890 / 62.9290 | +15.0110 (+11.7480 to +16.2650) | 3.9335 / 3.8600 | 48.7274 / 64.9447 | 67.6886 / 71.3440 | 67.9615 / 74.6188 | 5652 / 5668 |
| weak | 196645 | 49.5950 / 73.5735 | +24.4565 (+23.2850 to +25.1400) | 1.4100 / 1.5885 | 51.7388 / 78.5189 | 79.8359 / 171.5393 | 81.1229 / 189.2561 | 5652 / 5668 |
| aligned | 196645 | 36.4630 / 53.1455 | +16.0585 (+12.9610 to +20.9470) | 9.2060 / 12.9800 | 37.0345 / 54.0345 | 52.0182 / 79.4110 | 55.4028 / 83.7889 | 5652 / 5668 |
| change | 196645 | 54.3505 / 58.5350 | +11.5850 (+9.1960 to +15.4940) | 4.5625 / 10.1980 | 55.9142 / 60.6796 | 64.7882 / 81.3547 | 68.0285 / 224.5580 | 5652 / 5668 |
| multiple | 196645 | 31.6350 / 35.8805 | +4.4490 (+3.6430 to +5.1760) | 1.0385 / 0.5340 | 31.8336 / 36.3032 | 58.7092 / 56.8925 | 59.7472 / 69.4772 | 5652 / 5668 |
| noise | 196645 | 26.5305 / 39.5370 | +12.7410 (+12.0810 to +15.0170) | 0.6115 / 1.3105 | 26.7362 / 39.7539 | 38.5800 / 68.6718 | 39.6444 / 70.0043 | 5652 / 5668 |
| clip | 196645 | 26.3235 / 38.5865 | +12.2935 (+11.8850 to +12.4730) | 0.5515 / 0.8720 | 26.5774 / 38.8415 | 32.1071 / 49.3134 | 36.8402 / 55.0751 | 5652 / 5668 |
| gap | 196645 | 29.4700 / 38.1605 | +8.3855 (+7.9490 to +8.7150) | 0.4505 / 0.8140 | 29.7399 / 38.3530 | 37.3872 / 41.6241 | 44.4311 / 42.2348 | 5652 / 5668 |
| periodic | 196645 | 29.1730 / 27.9040 | -1.1935 (-1.6700 to -0.8880) | 0.5745 / 0.3945 | 29.3818 / 28.1231 | 36.2623 / 43.1749 | 47.3753 / 119.2028 | 5652 / 5668 |

All 11 dry controls used less median CPU. Only in the periodic comparison did blind use less median CPU than the label policy. In that case it skipped all updates, left all the echo and had a higher elapsed p95. For the long independent case the blind path itself had 36.6815 and 62.9290 ms median CPU in the two different runs. None of these timings demonstrates a live deadline. Keep the dry signal, clock refusal and privacy boundaries. No processing is enabled.

## Reproduction

Use the [isolated account](../progress.md#inputs-and-offline-verification) without host sound devices. Repeat the held-out run only for verification of the frozen rule. A changed rule would need new independent cases.

```sh
BLOOD_JOBS=2 make build/ae7 build/analysis_io.so build/pcm.so
BLOOD_JOBS=2 python3 -B tests/overlap.py
BLOOD_JOBS=2 python3 -B tests/overlap_cost.py --held-out
BLOOD_JOBS=2 python3 -B tests/overlap_cost.py --control dry --runs 30
BLOOD_JOBS=2 python3 -B tests/overlap_cost.py --control labels --runs 30
```
