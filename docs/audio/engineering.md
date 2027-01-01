# Processing cost and latency

[Audio guide](README.md) · [Sample precision](signal.md#precision) · [Review checks](evidence.md)

Preserve the exact reference path, authorization, output level, signal quality and failure handling before accepting a performance improvement. The current build targets a generic CPU within the supported Linux ABI. The following design choices depend on measured work and deadlines. They require no particular CPU model, core count or instruction set extension.

## Latency

At 48 kHz, a period of 128 frames spans about 2.67 ms. A buffer of 512 frames holds about 10.67 ms. Dropping from 512 to 128 frames reduces capacity by 8 ms. End-to-end delay also includes scheduling, stream startup, converter and DSP stages, downstream buffering and the return path. [Linux’s ALSA timestamping guide](https://docs.kernel.org/sound/designs/timestamping.html) distinguishes trigger, system, audio and queue observations.

At 96 kHz a 32-frame period spans about 0.33 ms. A fixed 1 ms pause could outlast even a two-period buffer. Direct nonblocking transfers use descriptor readiness, independent progress deadlines and cancellation. A short positive result advances exactly that direction. Repeated readiness without progress needs a bounded delay while peer, errors and cancellation stay observable. An XRUN means an underrun or overrun. Report it and stop.

`ae7 pcm measure line left uncalibrated idle` previews the loopback test. It needs a known, suitably attenuated analog path and separate playback and capture approval to run live. Disconnect headphones. A workload label alone generates no load. The estimator brackets the first accepted write in capture frames and looks for three known sequences. It rejects weak, ambiguous, inverted, clipped or discontinuous results. Report raw delay, bracket, spread, failures and calibration separately. Subtract only an independently measured external delay with stated uncertainty.

Keep rate, source, gain, processing and load fixed. Test the larger buffer first. Require every trial to complete without XRUNs or lost frames before considering smaller settings. A successfully configured device and an offline simulation give no measured physical latency.

In a [linked dry-plan experiment](../performance.md#review-and-startup), checking every sample and the graph again after configuration caught changes that the peak could not reveal. The extra read also held a simulated stream open while the filesystem responded. A bounded number of reads gives no upper bound on storage latency. The experiment stays separate from the installed CLI.

## Workers

In the project’s January 2027 fixture experiment the same analysis ran serially or through a task pool on synthetic markers with long silent gaps. One set of three markers ran slower with the pool. A batch of 32 sets finished sooner with the pool but consumed more aggregate CPU. The project performance report includes the paired results. These observations include startup, scheduling and shutdown. They do not predict an audio deadline on another machine.

Keep one owner for each ALSA transaction. Serial service simplifies cancellation, guard rechecks and recovery. Independent offline files, large filter partitions or separate measurement trials are candidates for parallel work. [A 2026 octave-filter study](https://dafx26.mit.edu/assets/papers/DAFx26_paper_44.pdf) demonstrates parallelism on one multistage workload. [A task-granularity preprint](https://arxiv.org/abs/2602.20561) examines how dependency structure affects scheduling overhead. Neither prescribes a thread count.

For any worker experiment, bound queues and memory, give stateful filters ordered ownership, and compare identical inputs and results. Measure elapsed time, total user and system CPU across all workers, context switches, peak memory and tail completion time. Test worker loss, stale input and cancellation while work is in flight. If a task finishes sooner by spending more CPU, report both results.

A [follow-up with bounded groups](../performance.md#bounded-batches) kept the same cancellation checks on both paths. Four active jobs still created five threads in one isolated trace. A large batch reduced typical elapsed time on this machine while increasing total CPU, peak memory and the longest one percent of group times on the sparse case. Both fallback controls remained serial. Job counts, runtime threads and memory in use are different measurements.

## Arithmetic

Measure early and late refusals as well as successful files. In the [reader comparison](../performance.md#snapshot-storage), initializing a complete snapshot in advance reduced CPU for valid full-length inputs. It also raised the maximum resident size on an invalid first sample. The CLI keeps the original serial reader.

Report cumulative allocation, simultaneously live bytes and maximum resident memory separately. The [offline analyzer study](../performance.md#heap-accounting) found 235 temporary byte buffers over one long input. A single buffer and the retained snapshot dominated the live peak. Observing resident memory also changes launch costs. Use the same observer on both sides and run the allocation profiler separately.

The native path preserves exact integer samples and retains short-transfer tails. Metering reuses a period. Recording reserves a finite destination and publishes only accepted bytes. Marker analysis retains one channel for correlation while checking both channels for clipping. It reuses overlapping window energy and rejects impossible candidates using a conservative bound on the uncomputed dot product. [Prefix norm bounds in similarity search](https://davidanastasiu.net/pdf/papers/2014-AnastasiuK-ICDE-l2ap.pdf) illustrate the general technique. The project-specific bound depends on its exact marker and thresholds. Re-prove it before changing either.

**Offline RMS.** Ten seconds of 96 kHz stereo contain 1,920,000 samples. At the negative S32 endpoint the sum of squares needs 82 unsigned bits per channel or 83 for both together. `ae7 analyze pcm` keeps channels separate. For each exact square q of a widened sample, add `q >> 32` and `q & 0xffffffff` to separate 64-bit sums H and L. Both sums stay below 2^53. Retain every carry in L. The exact total is `H × 2^32 + L`.

For S32, the normalized mean square is `(H × 2^-30 + L × 2^-62) / frames`. For any nonzero mean square, multiply its base-ten logarithm by 10 to express RMS in dBFS. Floating-point operations can round. The [public summary](../commands.md#offline-analysis) alone cannot establish exact energy. The development tests compare integer totals separately on synthetic inputs. This calculation creates no stream, alters no samples and gives no evidence of device latency.

**Future peak window.** A decreasing deque can find a rolling maximum with low amortized work. One new large peak can retire many old candidates at once. Compare worst-case work against a fixed reduction tree or [DABA Lite](https://hirzels.com/martin/papers/vldbj21-daba.pdf) for an associative maximum. The latter bounds aggregation work per ordered queue update. It guarantees no particular scheduling or memory latency. Feed ascending, descending, equal, alternating and isolated maximum sequences. Check tie handling, expiry, warm-up, flush and exact agreement with a direct search.

## Convolution

A short FIR can use direct dot products. For a long room response, [Gardner’s hybrid design](https://aes.org/publications/elibrary/elibrary-page/?id=7957) suggests handling early taps directly and later partitions with FFT blocks. The delay of the response, the algorithm’s buffering and operating-system scheduling are separate quantities. Larger blocks can lower average work while adding bursts. Measure the boundary where multiple partitions fall due together.

Build coefficients, plans, delay lines and scratch buffers before the first sample. Bound tails, memory and update behavior. Check coefficient order, impulse alignment, overlap, gain, phase, DC, cancellation and exact unprocessed bytes. [The 2026 Fluxion preprint](https://arxiv.org/abs/2610.24622) describes a versioned filter graph with stability checks before deployment. This is a design lead. No new runtime or dependency follows from the paper.

## Privacy

Keep meter and analysis outputs limited to necessary summaries. Treat recordings, personal calibration data, graphs, file paths, model inputs and individual responses as private. A new export needs explicit approval, a convention for provenance, a bounded size and a private create-new destination. Check that errors, cancellation and debugging output cannot disclose the input. Preserve existing files. Distinguish a failed stream from a later write or close error.

A future processing request must identify the source, destination, ordered stages, coefficients, format, channel map, maximum level, time limit and restoration plan. Recheck before the first sample and on invalidation. A stale or canceled plan has no authority. Stop the streams before recovery. Preserve the original error and unresolved cleanup together. The disposable playback test sends a single challenge to a temporary controlling terminal and checks expiry again throughout a simulated transfer. Its time limits are test inputs. The shipped command has no such challenge or new permission.

## Delivery

For a release, record source revision and working-tree state, compiler, ABI, build options, component versions and exact artifact hashes. Include every claimed route. Record distribution rights and notices for code, models, coefficients, test vectors and datasets separately. A publication describing a technique grants no permission to distribute its assets.

Keep the native CLI usable without a desktop. Check the optional comparison adapter separately. A future panel needs the agreed CLI hardware scope, an approved toolkit, keyboard and accessibility checks, and parity with headless behavior. A namespace rehearsal cannot establish real installation, upgrade, removal, boot or resume. Validate each distribution and component on its own evidence. See the [review map](evidence.md#review-map).
