# AE-7 and SB1521 compatibility

Creative's Windows specifications describe comparison targets. The Linux column records [observations](design.md#hardware-baseline) on one Linux Mint 22.3 system with kernel `7.0.0-56-generic` and ALSA 1.2.11. **A listener confirmed the SB1521 3.5 mm headphone path.** A listed control shows what the driver exposes. Its effect on the signal remains unverified. “Unknown” means evidence is missing.

## Offline file analysis

On 2027-01-01 UTC, CLI `716196a7942e0a3c1c3ece664708ddb3ff7d3e0522abfd1ffe527095b430cce8` passed [local stereo analysis](commands.md#offline-analysis) on synthetic files at 44100, 48000, 88200 and 96000 Hz. Fixtures covered S16_LE, sign-extended S24_IN32_LE and S32_LE. They checked endpoints, silence, high-precision peak and RMS, exact integer energy through a separate test build, interruption and output failure. Seven private-namespace traces covered success and refusals without a device, service, side file or child process. See the [matched cost measurements](performance.md#file-analysis-cost).

The same CLI on a working tree based on `879044f` passed a later [isolated check](testing.md#automated-and-isolation-checks) on 2027-01-01 UTC with 35 invocations. It checked the 26 generated files, inherited signal masks, late failures and exact output. The selected calls showed no device or service access. Separate short-output tests left a partial line and correctly failed. These observations apply to the specified Linux loader, trace classes, files and executable.

This feature reports digital samples only. No decoder, true-peak or loudness meter, correction, renderer, level change or file export is enabled by it. Hardware, listening and package results below retain their original build boundaries. The owner's original 250 Ω DT 1990 PRO with Dekoni Audio Elite Velour pads uses the inner SB1521 3.5 mm socket. Fit, wear, measured output and response remain unknown.

### Experiments outside the CLI

The following results come from separate test executables and generated data. The first trials used the development tree based on `d7a0078`. Later measurements identify the affected experiment. The CLI still exposes only the file analysis above for these tasks.

| Synthetic test | Observation | Still open |
| --- | --- | --- |
| Final integer words and reconstruction | A 64-word pattern gave an estimate about 3.29 dB below an ideal sinc model. [Rounding can also change the result](audio/dynamics.md#true-peak). | No protective ceiling, analog peak or general export claim. |
| [Full-length reconstructed peak](audio/dynamics.md#true-peak), based on `0bd6cf4`, 2027-01-01 UTC | A ten-second alternating pattern at 96 kHz gave a finite estimate 12.146 dB below the ideal result. All four rates agreed with an independent sum for the ideal model. | Synthetic stress case in a temporary build. No general allowance, standards conformance or physical level follows. |
| [Signed file bands](performance.md#signed-file-bands), based on `7e9afea`, 2027-01-01 UTC | Both methods matched independent power references across all 12 rate and width combinations. Only a single band and the total leave the fixture. | The 16-frame comparison could not establish lower CPU. No installed spectrum or headphone-response claim. |
| [Full convolution](performance.md#full-convolution), based on `7e9afea` and `e03ba82`, 2027-01-01 UTC | Both synthetic methods matched an independent integer reference through frame 960512 within 10⁻¹¹ FS. | Short filters cost more CPU with overlap-add. At 2049 taps peak memory rose. No live filter, preset or export. |
| [Private dry output](performance.md#private-dry-output), based on `470825d`, 2027-01-01 UTC | A fixed generated pattern survived review and file creation byte for byte at all three widths. Plan edits, revoked writes and late destination changes failed. | Disposable test only. No arbitrary source, processed output, playback or installed export command. |
| [In-memory chain](performance.md#in-memory-rendering), based on `1d97d40`, 2027-01-01 UTC | Independent final bytes agreed for both crop policies, all three equal-rate widths and twelve unequal rate pairs. A change hidden by rounding still invalidated the input. | The fixed test plan can only compare. A protective peak and any processed export or live route remain unqualified. |
| [Lookahead](performance.md#lookahead-cost), based on `347c948`, 2027-01-01 UTC | All four synthetic methods agreed on every tested stereo maximum. The bounded method covered delays from 0 through 480 frames. | No envelope, peak guarantee, latency recommendation or live scheduling result. |
| [Two-pass comparison](audio/dynamics.md#normalization), based on `06eb527`, 2027-01-01 UTC | An attenuation test retained only five of fourteen loudness blocks. Two trailing samples in another test exceeded the proposed reconstructed limit. | No automatic normalization, limiter, playback or device claim. |
| [Unseen synthetic placements](audio/listening.md#equalization), based on `a3e6c00`, 2027-01-01 UTC | Two bounded fits failed when a single ear worsened. One digital output peak could rise while the stereo maximum fell. | No physical fit, pad, response, amplifier, listening-level or preference measurement. |
| [Generated speaker and ear signals](audio/listening.md#speakers), based on `554b987`, 2027-01-01 UTC | All six feeds reconstructed their delayed sum. Coherent redirection overloaded the combined sub. Opposite ear signals disappeared in mono. | No hardware crossover, real speaker, binaural asset, localization or measured acoustic return. |
| [Synthetic echo](audio/restoration.md#echo), based on `08d7f68`, 2027-01-01 UTC | After retraining, held-out integer samples matched the original for two four-tap paths on a known clock. Clipping, a stale path and adaptation through overlap gave counterexamples. | No microphone measurement, source identification, speech score, retention or capture processing. |
| [Blind echo decisions](performance.md#blind-echo-decisions), based on `e03ba82`, 2027-01-01 UTC | The same synthetic observations represented both a changed echo and a wanted near signal. All 120 held-out summaries matched the integer model. | The blind rule failed 24 of 40 cases. No live echo processing, speech or capture claim. |
| [Bounded marker batches](performance.md#bounded-batches), based on `d1e6494`, 2027-01-01 UTC | Two serial fallback controls made no new threads. Pooled trials increased total CPU and maximum peak RSS. | No worker-backed transfer, portable speed or device latency claim. |
| [Snapshot storage](performance.md#snapshot-storage), based on `5e4b930`, 2027-01-01 UTC | Prefilling reduced preview CPU but made early failure more costly. A separate trial changing peak updates increased preview CPU. | Keep both changes out of the CLI. Measurements on one host leave the earlier 24-bit regression open. |
| [Copying validated blocks](performance.md#snapshot-storage), based on `7567e20`, 2027-01-01 UTC | Generated bytes and refusal behavior matched. The 24-bit preview and maximum 24-bit analysis both used more CPU. | Disposable generic build on one loaded host. The serial CLI reader remains in place. |
| [Signed 24-bit range](performance.md#snapshot-storage), based on `c2af919`, 2027-01-01 UTC | Both executables preserved the original error order across mixed invalid signs and raw markers. Both target CPU intervals missed the criteria. | Generated cases on one host. No reader or carrier policy change. |
| [Heap accounting](performance.md#heap-accounting), based on `74b4f8b`, 2027-01-01 UTC | The 26 generated files reached 7,713,120 peak live bytes in the tracked Blood heap. The observer comparison exceeded a CPU or p95 limit in 21 cases. | One host. These counts exclude untracked operations. No real-time guarantee. |
| [Reusing the input buffer](performance.md#reusing-the-input-buffer), based on `d6473e0`, 2027-01-01 UTC | Eleven tracked allocations replaced 245 at maximum duration. Peak live bytes stayed equal and both signed 24-bit targets used more CPU. | One-host test build. Eleven workloads missed a comparison limit. The CLI reader is unchanged. |
| [Bound dry plan](performance.md#review-and-startup), based on `0abf619`, 2027-01-01 UTC | A change to a final sample or plan whitespace after simulated negotiation allowed zero frames. A stop after a short write retained the 37 accepted frames and closed once. | No actual map, queue, performance deadline, recovery or processing claim. |
| [Expiry in a linked test](performance.md#review-and-startup), based on `d4ac0ec`, 2027-01-01 UTC | Stale and redirected responses failed. Expiry at readiness left zero frames. Expiry during the first write retained 43 accepted frames. The challenge stayed out of redirected output. | Generated material and a pseudo-terminal only. No live permission, response deadline for a user or bound on physical output. |
| [Expiry during a linked file check](performance.md#review-and-startup), based on `e03ba82`, 2027-01-01 UTC | Across 22 expiry points and 22 SIGINT points the guarded test started no later chunk or plan read. Neither test submitted a frame after these injections. | A partially returned read still finished the current chunk. No bound on a blocked call or live setup. |
| [Reproducing linked tests](performance.md#reproducing-linked-tests), based on `879044f`, 2027-01-01 UTC | Five pairs of complete fixture executables matched with fixed internal paths. The repeated duplex comparison stopped before the ready peer at higher CPU and p99 cost. | Optional private namespaces, simulated devices and 1050 measured pairs. Ordinary paths can vary. No real-time or physical result. |
| [Partial file reads](performance.md#stopping-between-partial-reads), based on `6b6d1e6`, 2027-01-01 UTC | 18 simulated interruptions, 27 subsequent calls in the control and zero in the trial. Both preserved exact accepted data on nine successful cases. | File, clock, signal and control fixtures. The first 270 pairs missed two CPU limits. The six-build series at `151d89d` includes three simulated turns above the nominal duration and a retry CPU miss on cancellation. A blocked read and the gap between checking and acting remain unresolved. |
| [Filter decay](performance.md#filter-decay), based on `151d89d`, 2027-01-01 UTC | 58 synthetic checks matched 89,424 output words at four rates, including nonzero state at zero reported energy. | Test-only static section, ordinary binary64 operations and independent zero-state runs. No audibility, live filter, hardware or timing guarantee. |
| Evidence consistency on 2027-01-01 UTC | Four earlier fixture pairs matched their working-tree pins and were stale when checked as clean builds. | The checker cannot certify how the observations were obtained or qualify a package. |
| Generated stereo measurements on 2027-01-01 UTC | Two 26-file runs on CLI `716196a7` matched all 52 integer channel energies across four rates and three widths. Reports were identical. | Fixture evidence only. The separate energy probe stays out of packages. No analog or listening claim. |
| [Stereo metering](audio/dynamics.md#loudness) and [spectrum](audio/signal.md#reading-a-spectrum), 2027-01-01 UTC | All three source widths passed synthetic conversion and meter checks. On a generated 96 kHz file the two meters differed by about 13 LU at 23 kHz. Partial bands summed to the reference power. | Results depend on the chosen filters and windows. No programme, conformance, listening or hardware claim. |
| [Converter response](performance.md#checking-the-converter-response), based on `af897f1`, 2027-01-01 UTC | Conditional ripple and stopband limits held for 12 generated filters. A deliberately added peak violated the limit between spot checks. | Finite digital coefficients and explicit arithmetic assumptions. No shipped conversion, acoustic claim or trigger for processing. |
| [Local codec comparison](audio/codecs.md#local-comparison), 2027-01-01 UTC | Existing FFmpeg 6.1.1-3ubuntu5 preserved 16-bit and packed 24-bit integers in the generated FLAC cases. Its 32-bit inputs lost precision at all four rates. | External tool only. No native decoder, encoded output, receiver, loss recovery or listener claim. |
| [Stored file seeks](performance.md#stored-file-seeks), based on `99caf94`, 2027-01-01 UTC | 60 FLAC seeks matched the same decoder after trimming, despite four earlier S32 source failures. None of 40 direct Opus seeks matched its reference. Both decoders changed samples outside requested gaps. | Generated files and two decoders in the existing external tool. No audio import, concealed recovery, listening or format-wide result. |
| [Reconstruction bounds](performance.md#reconstruction-cost) on synthetic stereo, based on `b264509`, 2027-01-01 UTC | The independent short-vector checks bounded the largest normalized peak difference at 0.00004002 for this model. One alternating pattern peaked at 0.646506 in the model and about 0.864098 under ideal sinc. | A narrow calculation interval for one waveform model cannot establish a general ceiling. The serial reference stays test-only. |
| Simulated 48 kHz stereo duplex with a 32-frame period and 128-frame buffer | With a full write accepted and cancellation inside it, the native loop submitted 128 playback and 32 capture frames. A trial limited to one period with extra cancellation checks submitted 32 and zero. | Only the trial stopped before the peer read. Native behavior is unchanged. Physical queues, timing and device recovery remain unverified. |

Follow-up on `b264509` with the [linked trial](performance.md#duplex-service) on 2027-01-01 UTC covered four rates, unequal readiness, a late stop and possible ring occupancy. The added guard checks cost CPU at every setting. No actual queue, scheduler deadline, converter, physical route or live stop was measured.

## Read-only diagnostics

On Mint 22.3 on 2026-12-31 UTC, both isolated status watches used one read-only control open and four successful endpoint queries. Ordinary status made 74 mixer reads and zero TLV reads. With `--levels` it made 101 mixer reads and 42 TLV reads. Neither trace showed a PCM open, lock, write, subprocess or socket. The isolated desktop client could not connect. The executable linked libasound, libc, libm, the loader and vDSO.

Independent arithmetic from the hardware DB_SCALE records agreed with Master 73 at −26.00 dB, both Front channels 90 at 0.00 dB and both Capture channels 99 at +9.00 dB. These are snapshots of driver controls. The [listening pass](#operator-result) used other settings. Both [stock defects](kernel.md) reproduced through the levels report. On the default simulated card, Input Source passed and Wedge Angle correctly failed. Missing or duplicate rows returned 2 in each checker, with and without levels.

Separate host traces covered 21 previews including EQ load, routing, stereo file playback, both stereo optical previews, AC-3 file inspection and the duplex probe. Each used one read-only control descriptor. No lock, write, open of a PCM node, socket or child process appeared. Status matched before and after. These traces did not exercise the applied commands on hardware.

On 2027-01-01 UTC the CLI `af32d732ee1b51aaac8545d0d862d3cff6148d812c00795d3ccc4442bb5199e8` repeated both isolated watches and all 21 previews with the same read counts and matching status before and after the previews. In the normal desktop session each 100 ms watch timed out with an unchanged initial snapshot when its explicit watch heading and timeout line were removed. Both ordinary reports matched their watch snapshots. The 32 separate level rows left the plain report intact. The SHA-256 digests were `a0ee6b2eee617bb73931f51190ba749fe3f2c89c1f928d0806fb26b64d891496` for plain output and `d34c609246c83a71ef1115636917c8dd853e8cc35b675226faf89c0201e8e1cc` with levels. These digests describe this card and moment only.

**Earlier development check, 2027-01-01 UTC.** The native executable `b43fba2acf845e061e8844cdfd3f47a54a9f7b5ced54c13e71534ec93a4abe4d` matched the two earlier report digests and all 32 level rows. Both 100 ms watches timed out normally with the same snapshots. In socket isolation the two watches again made 74 and 101 value reads, 0 and 42 TLV reads and four endpoint queries each. All 22 previews, now including a v2 listening profile, passed their individual trace checks. Status matched before and after. These commands used no live PCM open, write or lock.

**Unresolved earlier observation.** In one separate run at the end of 2026-12-31 UTC, build `989e4e18` passed each preview trace but its before and after status differed. The original checker discarded the differing rows. No cause or affected control can be assigned. Later observations matched. The checker now preserves a bounded diff on a failure.

Both [CA0132 candidates](kernel.md#repeating-the-isolated-link-check) applied separately and together to all three pinned source revisions. Four Ubuntu module variants linked with matching name, license and vermagic. BTF was skipped. Both candidates remain uninstalled and untested at boot or resume.

## Transaction fixtures

In a dedicated namespace with sound hardware and sysfs hidden, the actual CLI passed separate syscall and simulated ALSA checks for preview and confirmation of a temporary headphone route, EQ restore, duplex probe, headphone test, headphone reference, EQ comparison, duplex test, loopback measurement, named meter, private recording, isolated rear speaker, file playback, optical stereo and simulated AC-3 transport. The probe opened, configured and closed both simulated streams without a start, transfer or change to the mixer.

The current isolated run covered 20 preview and confirmation pairs. It included both EQ and listening profile restoration, analog input, monitor, stereo S32, 5.1, and 16-bit and 24-in-32 file playback. Each selected input file was opened once during a preview and twice for confirmation. Short reads left the unaccepted bytes out of the recording. An asymmetric sample ramp checked the per-channel peak in each vector position and across short tails. [Measured CPU results](performance.md#cpu-review-on-2027-01-01-utc) describe synthetic work on this host.

The offline CLI verifies composite route, channel and EQ planning, both paths' guards, terminal review, cancellation and a fresh comparison before execution. The test process changes the control label, access, scale, level, file, source, endpoint or output while review is visible. Those changes invalidate the request. After negotiation, simulated output, level, input and monitor drift prevented every start and sample transfer. Interrupts during activation and playback entered cleanup. A failed gain restoration kept the dependent Master switch muted while capture settings recovered. Tests also reject an active mirror before playback reservations, invalid Wedge Angle reactivation, contradictory crossover reloads and changed channel maps after event subscription. An unsafe reversal leaves the affected switch disabled with a partial-restoration report. These are simulated controls and streams. The earlier live operations below predate the new confirmation behavior.

Malformed booleans, changed enum shape, lost lock ownership, and a changed rendered operation or version invalidated fixture operations. Preparation guarded mixed mute states and delayed unmute until after speaker crossover changes. Mode and ownership checks passed under permissive and restrictive umasks. V1 EQ round trips, explicit v2 migration, switch restoration and constrained review passed on fixtures. Profile files and the purpose label provide no signal or loudness evidence.

The owner confirmed the physical DT 1990 PRO 250 Ω markings and fitted Dekoni Audio Elite Velour pads. Fit, wear, amplifier output and response under load remain unmeasured.

The [reference command](testing.md#headphone-reference) passed simulated manual and automatic selection, Low-label and dB checks, control and file drift, repeated mute transitions, failure recovery and route restoration. A simulated restoration error kept Master muted. Three real read-only previews covered the card and both module connectors. No new listening, electrical, response or switching result follows from those previews.

## Routing and capture

See Creative's [jack diagram][jacks], [AE-7 FAQ][faq] and [Sound Blaster Command guide][command]. The SB1521 uses two analog cables. A jack event alone cannot identify the module or reveal the knob position.

| Feature | Windows or hardware reference | Linux evidence | Next check |
| --- | --- | --- | --- |
| Output selection | Speakers or headphones | Manual Speakers → Headphone → Speakers verified by readback with auto detection off | Compare plug events, automatic switching and manual override at the card. Verify the inactive output stays quiet. |
| SB1521 headphones | 3.5 mm and 6.3 mm sockets with a shared level knob | 3.5 mm passed left then right at 48 kHz S16_LE, Low gain, peak 512/32768. The first test at peak 32 was inaudible | Compare the 6.3 mm socket with the direct card jack. Check knob travel and isolation. |
| Amplification and mixer | Three gain ranges, volume and mute | Low gain observed. Master mute and restoration verified by readback | Verify channel levels and mute with a suitable load. Check gain separately. |
| Shared input | Select microphone or line input. Command also lists a headset mic. | `Input Source` read Microphone while the desktop showed Line In | Test known sources separately at the card and module. Check the headset input independently. |
| SB1521 microphones | 6.3 mm takes priority over 3.5 mm, then the built-in mic | Unknown | Use a local meter to identify each mic alone, then verify priority with both sockets occupied. |
| Mic controls | Capture level, boost, mute and monitoring | Analog input transferred 48,000 frames with Microphone selected and boost at 0 dB. Physical source unknown | Verify mute and levels without feedback. Test monitoring separately. |
| What U Hear | Record the playback mix | Separate CA0132 capture endpoint configured without sample transfer | Confirm a known playback signal reaches monitor capture independently of mic capture. |

### Capture fixture evidence

The [named meter and recording](testing.md#named-inputs-and-recordings) ran on an isolated simulated device. Both commands transferred exactly 173 frames in the traced example. Only the confirmed recording created a mode 0600 file. Tests verified exact stereo bytes at 44.1, 48, 88.2 and 96 kHz in S16_LE and S32_LE, short reads, full-scale counts, drift, permission masks, competing writers, disk-full, sync and close errors. Interruptions during capture created no file. An interruption during the final write reported the saved artifact. Both stock previews used one read-only control descriptor, 74 mixer reads, three TLV reads and eight endpoint queries each. No physical microphone, line, monitor, headset or feedback path was validated by this work.

### Analog speaker evidence

[Isolated speaker tests](testing.md#analog-speakers) verified both stereo and all six 5.1 slots on fixtures, including silent neighbors, short writes, missing and permuted maps, full-range and crossover changes, stale mutes, underrun and failed recovery. A simulated 40 Hz rear-left trial submitted 24,000 frames in the separate namespace. The stock speaker and general 5.1 previews each used one read-only control descriptor, 74 mixer reads, 12 TLV reads and eight endpoint queries. A stereo setup blocks the general 5.1 test. Placement, crossover, leakage and speaker delay are unmeasured. See the [source discrepancy and delay limits](kernel.md#speaker-crossover-and-delay).

## Streams and formats

The [technical specifications][spec] list Windows formats by path. Confirm each combination of rate, sample format and channel count on the selected ALSA hardware endpoint. Record what the device accepts and what the listener or receiver actually gets.

| Feature | Windows reference | Linux evidence | Next check |
| --- | --- | --- | --- |
| Analog PCM | Stereo and discrete 5.1 up to 32-bit / 96 kHz with DSP | Stereo transfer and 3.5 mm listening pass. Six-channel negotiation passed | Identify all six channels individually through front, rear and center/subwoofer cables. |
| Recording | Mic up to 32-bit / 96 kHz, line up to 24-bit / 96 kHz, monitor up to 32-bit / 48 kHz | Live analog peak meter passed. Monitor negotiation only on hardware | Check channel count, source isolation, clipping and accepted formats per input. |
| Duplex and latency | ASIO 2.3 driver listed. No latency target established here. | Three duplex buffer sizes configured on hardware. Simultaneous transfer verified on fixtures only | Measure round-trip delay and underruns or overruns with a suitable loopback at each buffer size. Check busy-device handling. |
| Direct Mode | Stereo PCM up to 32-bit / 384 kHz with effects bypassed. [Native DSD64][faq] is a separate format. | Unknown | Verify negotiation, bypass and restoration. Require independent evidence of native DSD before sending DSD. |
| Optical stereo | S/PDIF PCM up to 24-bit / 96 kHz | Earlier digital configuration. Stereo receiver confirmation, switch handling and map checks simulated | Verify optical receiver lock, level, rate and left/right channels. |
| Optical passthrough | [Command][command] disables encoding for pre-encoded material | Preframed AC-3 inspection. Simulated transport only. No qualified production receiver | First qualify stereo. Verify a separate decoder and receiver feedback, codec, level and channel placement. |
| Live encoding | [Dolby Digital Live and DTS Connect][faq] | ALSA A52 plug-in present in the local libasound2-plugins package. No encoding tested | Verify receiver decoding per encoder. Record software AC-3 separately from vendor or hardware encoding. |
| Mirrored stereo | [Command][command] can send stereo to analog and optical outputs with encoding off | Unknown | Confirm both outputs concurrently with speakers and a receiver. |

### Optical evidence

On the host, IEC958 playback and mirroring were off. The observed consumer mask began `0f:ff:00:00` and the default status began `00:12:00:00`. Each optical preview made 74 mixer reads, zero TLV reads and eight successful endpoint queries. No receiver or optical output was tested.

The [isolated tests](testing.md#optical-output) traced the stereo switch and a separately linked simulated decoder with one 1536-frame burst. Multi-burst fixture tests preserved exact bytes through short writes, checked both status transitions, rejected pauses and bad frames, and stopped after 37 accepted frames on decoder or status loss. A conflicting channel status survived rollback. Independently regenerated 192 and 384 kbit/s stereo and 448 kbit/s 5.1 vectors decoded to 4608 frames per channel over three repeats with liba52. These silent fixtures cannot demonstrate physical channel placement or real receiver behavior.

### Offline negotiation coverage

Inventory fixtures rejected a mismatched card, device, subdevice or direction. Raw subdevice counts remain visible. Probes and transfers refuse a selected direction with multiple or missing subdevices or impossible availability. A subdevice index or count that changes during reservation stops the operation. Each of the four real endpoint directions reported one subdevice. The new checks on open and after negotiation have fixture coverage only.

The simulated probes exercised stereo, 5.1, digital, input, monitor and duplex with S16_LE, S24_LE and S32_LE at 44100, 48000, 88200 and 96000 Hz. The boundary tests distinguish missing and swapped maps, reject access and width drift, report unknown and contradictory precision, and cover a negotiation failure followed by a close error. The new diagnostic fields have one live stereo result below. In particular, the fixture's S24_LE success does not supersede the hardware rejection below.

The new six-slot tone generator and duplex meter passed simulated S16_LE and S32_LE transfers at all four fixture rates. Signed extrema, precise fades, empty slots, repeated short writes, the signed 24-in-32 file conversion and stale-source rejection passed. Scripted monotonic time and simulated readiness verified independent stalls, interrupted waits, cancellation and preservation of drop and close errors. The original 48 kHz S16_LE stereo and six-channel byte streams matched exactly. [Offline resource costs](performance.md) do not measure physical latency. No wider transfer or file playback was attempted on the card.

The [analog loopback procedure](testing.md#analog-loopback) passed synthetic delay, calibration, uncertainty and rejection cases. Its preview passed the read-only host trace. Its confirmed invocation was traced only on a simulated device. There is no physical latency measurement or qualified low-latency setting.

### Live configuration results on 2026-12-31

**Additional single probe at 22:55 UTC.** With explicit one-use permission, executable `8e4af72731073de2dd1324dead5d9c858e09656f50458490dd27107166655761` ran `./build/ae7 pcm probe stereo 48000 S16_LE --apply` once. Exact readback was analog playback, RW_INTERLEAVED, FL/FR, 16-bit format and storage, STD subformat, 16 reported significant bits, 128-frame period and 512-frame buffer. The trace showed two read-only control opens, one additional writable control open with PCM_PREFER_SUBDEVICE, one nonblocking playback open and four closes. HW_PARAMS, SW_PARAMS, PREPARE, DROP and HW_FREE occurred once each. The two mapped offsets were the ALSA status and control pages. There was no start, sample I/O, mixer write, lock, socket or child process. Complete `status --levels` output matched before and after (SHA-256 `d34c609246c83a71ef1115636917c8dd853e8cc35b675226faf89c0201e8e1cc`). Converter precision and acoustic performance remain unmeasured. The permission expired after that probe.

**Earlier results.** The probe used direct hardware, interleaved samples, exact 128-frame periods and a 512-frame buffer. Each row represents a separate set of combinations. The driver reports significant bits in the PCM format. Converter precision, optical payload and latency need separate measurement.

| Path | Channels | Accepted for S16_LE and S32_LE | Rejections |
| --- | --- | --- | --- |
| Analog playback | 2 | 44100, 48000, 96000 Hz | S24_LE at format selection, 192000 Hz at rate selection for the other formats |
| Analog playback | 6 | 44100, 48000, 96000 Hz | Same |
| Digital playback | 2 | 44100, 48000, 96000 Hz | Same |
| What U Hear capture | 2 | 44100, 48000, 96000 Hz | Same |

Of 48 attempts, 24 configured and closed, 16 failed format selection and 8 failed rate selection with `EINVAL`. The trace showed no PCM start, sample transfers, mixer writes or socket connections. The status snapshots matched before and after. Analog input and duplex were skipped because capture had no available subdevice. An earlier stereo probe with unconstrained buffering failed at `HW_PARAMS` with `ENOMEM`. Specifying period and buffer resolved the observed failure.

After analog capture became free, separate checks configured stereo analog input at 48 kHz S16_LE with a 128-frame period and 512-frame buffer. Full duplex at the same rate and format accepted period/buffer pairs of **128/512**, **64/256** and **32/128** frames in both directions. Each trace showed simultaneous open handles for duplex, no starts, transfers, mixer writes or socket connections. The smallest buffer holds 2.67 ms of samples. Actual latency and sustained duplex operation remain unmeasured.

In a separately authorized one-second analog capture, the meter reported peaks of 27 and 28 out of 32768 with Microphone selected, capture enabled and boost at 0 dB. No samples were saved. The status snapshots matched. A controlled acoustic test is needed to identify the microphone.

### Operator result

The module used the inner 3.5 mm headphone socket with its knob above zero. A direct stereo transfer with Speakers selected was inaudible there. With Headphone selected, the listener reported silence at −60.2 dBFS and confirmed **left then right** at −36.1 dBFS. Each test transferred 48,000 frames. The native headphone tests held the gain at Low, master at 85/99 and auto detection off, and restored Speakers. Before and after status matched. The desktop marked the headphone port unavailable. No desktop playback was verified.

A later independent read showed Master and Front at maximum. The cause is unknown. Always check current levels and lower them before listening. The expanded level checks and rollback handling were tested on simulated controls after the listening test. The live preview was repeated without playback.

## Processing and profiles

The boot log recorded DSP initialization. Establish each [Command][command] feature independently. Similar names do not establish that Linux and Windows use the same algorithm.

| Feature | Windows reference | Linux evidence | Next check |
| --- | --- | --- | --- |
| Playback processing | Ten-band EQ, SBX surround, Crystalizer, bass, Smart Volume, Dialog+ and Scout Mode | Ten EQ bands, presets, surround, Crystalizer, X-Bass, Smart Volume and Dialog Plus exposed. No listening comparison | Compare a repeatable source with one setting changed, then restored. |
| Bass management and calibration | Speaker size, full-range selection, level and distance | Layout, full-range, bass redirection and crossover controls exposed | Measure bass routing, crossover, level and delay per channel with a subwoofer and measurement mic. |
| Headphone processing | [Virtual 7.1][faq] and headphone presets | Unknown | Test positional cues separately from discrete speaker output. |
| Digital filters | Command applies filters in Direct Mode | `AE-5: Sound Filter` exposed | Measure response with a suitable analyzer and record the active mode. |
| Voice processing | Noise reduction, echo cancellation, leveling, mic EQ and voice morphing | Voice Focus, mic SVM, noise reduction and VoiceFX exposed. Wedge Angle returned an invalid default | Use repeatable input and compare each effect with bypass. |
| Control panel | Saved EQ and SBX profiles per output | CLI saved the ten live EQ controls and previewed all ten unchanged at 24. Profile writes and rollback tested on fixtures. Panel and automatic per-output selection pending | Verify response with a known signal and compare CLI and panel readback. |

### CA0132 coverage and limits

The [comparison CLI](testing.md#processing-comparisons) passed simulated single-effect, profile, shape, stale-cache, conflicting renderer, underrun and restoration tests. The SB1521 music band preview on stock hardware used one read-only control open, 74 value reads, five TLV reads and eight endpoint queries. A separate fixture trace verified the entire mute, compare and return sequence. Neither establishes an audible change.

| Facility | Direct implementation or blocker |
| --- | --- |
| Playback levels, mutes, amplifier and auto selection | Per-channel planner and exact observed gain labels. Low is required for headphone trials. No analog gain, clipping, load or jack isolation measurements. |
| Equalizer and presets | Ten raw bands, current preset choices, v1 EQ and v2 purpose profiles. Independent driver caches require a physical reference and recovery check. |
| OutFX, Crystalizer, Dialogue, Smart Volume and X-Bass | Separate switch and amount trials with Smart setting or X-Bass crossover as applicable. Response, distortion and processing delay unknown. |
| Surround and virtual 7.1 | Explicit single renderer and raw Surround amount. No evidence of a selectable discrete eight-channel headphone renderer, positional accuracy or vendor parity. |
| Sound Filter | Operator baseline must agree with the cached label. [Initialization discrepancy](kernel.md#filter-and-eq-follow-up) still needs clean boot and resume evidence. |
| InFX, Voice Focus, Mic SVM, Noise Reduction and VoiceFX | Raw typed switches, level and label selection through `route set`. Invalid Wedge Angle blocks writing it. Physical focus, noise and voice response unknown. No independent echo cancellation or mic EQ controls observed. |
| Speaker size and crossover | Raw full-range switches, bass redirection and crossover available. No per-speaker distance or delay element observed. |
| Scout Mode and proprietary encoders | No corresponding named native control or demonstrated equivalent. No vendor processing substituted. |
| Direct Mode, DSD and higher rates | OutFX off leaves bypass unverified. No demonstrated direct transition, native DSD stream or supported 192 kHz PCM path. See the individual [format results](#live-configuration-results-on-2026-12-31). |
| Jack flags, volatile maps, IEC958 masks, user PCM volume | Observe only. No connector identity, decoder, calibrated placement or safe hardware gain follows from these controls. |

Only headphones and the SB1521 are confirmed for these comparisons. No analyzer, test load, loopback cable, 5.1 speaker array or compatible optical receiver has been confirmed.

## Qualification

### Optional desktop comparison

On 2027-01-01 UTC, Linux Mint 22.3, PipeWire 1.0.5, WirePlumber 0.4.17 and libasound 1.2.11, adapter `6ef7eec2e0988970eede47e72a25367e15023df565c7fc7b6b310a5bf740ec6b` matched one device by PCI address, identifiers and card. The analog stereo duplex profile reported ACP enabled. UCM status was unknown. Direct link counts were zero for the matching two-channel sink and source at this instant. The input port `analog-input-linein` disagreed with ALSA Microphone. Output `analog-output-lineout;output-speaker` agreed with manual Speakers. This is a successful diagnostic comparison. The physical source is unresolved.

A second check on the same date with adapter `c8788d63f92058d879aae4b4e62f8e5a17f1256332cd05177737de45fabc2b3a` and the then-current CLI `b43fba2a` reproduced the input disagreement and output agreement. The active direct link counts were zero at that instant. Native levels matched before and after the comparison.

With the [snapshot piped in](testing.md#3-optional-desktop-comparison), the isolated adapter made one read-only control open, 74 mixer reads, no TLV reads and four successful endpoint queries. There was no PCM open, subprocess, socket or change to the surrounding native levels. Separate fixtures covered two cards, missing sessions, stale identities and indirect streams. The adapter ships separately. No UCM configuration, routing policy or desktop service was installed.

### Release status

The [offline package comparison](testing.md) covers the two development packages and only the generated stereo analysis cases on the CLI. It can show that the same source, artifacts, declared methods and route inventory are under review. An exact comparison still leaves installation, native audio and physical evidence to be established separately.

**Development only.** The default [evidence report](testing.md#release-evidence) distinguishes the native CLI and optional comparison program. The earlier CLI's three Mint desktop observations do not transfer to the analyzer build. Its normal report has 100 open cells. The unchanged adapter retains one matching observation with 57 gaps. Neither component passes strict qualification. Earlier stream configurations, transfers and listening results have their own build and date limits. An isolated socket environment and simulated package roots do not satisfy an ALSA-only installation. Ubuntu 24.04 hardware, adverse conditions, real installation, upgrade and removal, boot and resume remain pending. The panel awaits a passing agreed CLI scope and an approved toolkit. See the development checkout's `docs/specs/qualification.json` for the individual records and `docs/specs/progress.md` for build checks.

Follow the [operator tests and result format](testing.md#physical-tests-to-run-with-an-operator) only with explicit approval for live changes and audio. Record fixture tests separately. Repeat on Ubuntu 24.04 LTS and Mint 22.3 with other cards present, after suspend and cold boot, and across package installation and removal. Check the ALSA-only core independently of optional UCM2 and desktop integration. A suspected kernel fault needs a direct ALSA reproduction and [driver comparison](design.md#when-to-work-on-the-kernel).

[jacks]: https://files.creative.com/manualdn/Manuals/TSD/14188/7g41NgsIQX/SB%20AE-7%20-%20Quick%20Start%20Guide.pdf#page=1
[faq]: https://support.creative.com/kb/ShowArticle.aspx?c=&sid=200206
[command]: https://support.creative.com/kb/ShowArticle.aspx?sid=200221
[spec]: https://support.creative.com/kb/ShowArticle.aspx?c=&sid=200208
