# ae7-linux

Native Linux controls and audio checks for the Creative Sound Blaster AE-7 (SB1800) and SB1521 Audio Control Module. The Blood CLI talks directly to libasound and the existing Linux HDA and CA0132 drivers. It works without a graphical session or desktop audio connection.

**Development build.** A listener confirmed left and right playback through the SB1521 3.5 mm headphone socket on Linux Mint 22.3. The [compatibility matrix](docs/compatibility.md) distinguishes this result from mixer readback, PCM negotiation and untested paths. Ubuntu 24.04 hardware validation is pending.

## Where to start

| I want to | Start here |
| --- | --- |
| Check a stereo file without a sound card | [Offline analysis](#offline-analysis) and [read the levels](docs/audio/dynamics.md#levels) |
| Check the card or choose the correct socket | [Build and inspect](#build-and-inspect) and [connect the module](#using-the-desktop-module) |
| Find a command, option or confirmation requirement | [Command reference](docs/commands.md) |
| Understand audio quality, compression and measurement | [Audio guide](docs/audio/README.md) |
| Understand levels or troubleshoot an unexpected route | [Hardware guide](docs/testing.md) and [common issues](docs/testing.md#troubleshooting) |
| Compare the headphone paths and pads | [Headphone reference](docs/headphone-quality.md) |
| Assess CPU cost, memory or threading | [Controlled comparisons](docs/performance.md#cpu-review-on-2027-01-01-utc) |
| Inspect the packages and their limits | [Package guide](packaging/README.md) and [qualification](docs/compatibility.md#qualification) |

An installed development package includes `man ae7`. The optional adapter provides `man ae7-desktop`. In a source tree, use `man -l packaging/man/ae7.1` or `man -l packaging/man/ae7-desktop.1`.

## Build and inspect

Use Linux x86-64 with [Blood 0.0.29](https://github.com/anomalyco/blood/releases/tag/v0.0.29), Clang 19, Make and the ALSA development library. From the repository root, as an ordinary user, run

```sh
make
./build/ae7 --version
./build/ae7 --help
```

After building, the executable works from any directory. No driver installation or service changes are needed.

### Offline analysis

For a [raw stereo file](docs/testing.md#offline-analysis) containing exactly two 16-bit frames at 48 kHz, run

```sh
./build/ae7 analyze pcm example.raw 48000 S16_LE 2
```

This reads eight bytes and prints one private JSON line with the sample peak, RMS, zeros and signed full-scale counts for each channel. It needs no sound card, plays nothing and changes no levels. Specify the actual [format and frame count](docs/commands.md#offline-analysis) of your file. A digital peak cannot tell you how loud a headphone will sound.

### Inspect the card

With normal sound device access, run

```sh
./build/ae7 status
./build/ae7 status --levels
./build/ae7 status --watch 1000
```

Status identifies the PCI device, subsystem and codec, opens the verified hardware control read-only, and lists endpoints and mixer values. The watch adds at most one event or a timeout in milliseconds. Availability is a snapshot.

`--levels` adds separate per-channel driver dB rows and works with `--watch`. A raw maximum can exceed 0 dB. Master and Front have different scales. These readings cannot establish sound pressure at the headphones.

## Using the desktop module

[Creative’s jack diagram](https://files.creative.com/manualdn/Manuals/TSD/14188/7g41NgsIQX/SB%20AE-7%20-%20Quick%20Start%20Guide.pdf#page=1) labels the inner 3.5 mm socket **6** for headphones and the outer one **5** for a mic. The module's headphone lead goes to **8** on the card, and its mic lead goes to **7**. Socket **9** is front speaker output. The analog module has no separate ALSA card or readable knob position.

These commands **only preview** the operation.

```sh
./build/ae7 route headphones
./build/ae7 route speakers
./build/ae7 route mic
./build/ae7 pcm probe stereo 48000 S16_LE
./build/ae7 pcm probe duplex 48000 S16_LE --period 64 --buffer 256
./build/ae7 pcm test headphones
./build/ae7 pcm reference sb1521-3.5 manual
./build/ae7 pcm compare sb1521-3.5 music none band 4 22
./build/ae7 pcm test stereo --rate 44100 --format S32_LE
```

**Compatibility change.** Appending `--apply` now presents a fresh review in the terminal. Only an exact confirmation of that operation proceeds. EOF, rejection and stale settings stop it before execution. Where permitted, piped confirmation requires a [matching private review](docs/testing.md#constrained-review) and a fresh challenge. Regenerate old v1 reviews. The EQ and listening file formats are unchanged. Gain and boost changes also require `--accept-levels`. Stop other playback, lower levels, and keep headphones off your ears before switching. `route headphones --apply` selects the headphone path and disables auto detection until changed. `pcm test headphones --apply` selects it temporarily, plays a short stereo pattern and restores the prior selection. The [headphone reference](docs/testing.md#headphone-reference) also reviews output processing and temporary muting across both route changes. Generic PCM tests use the current mixer route. A probe opens and configures hardware without transferring samples. See [test levels, capture and recovery](docs/testing.md).

`pcm play FILE RATE FORMAT FRAMES` previews a bounded raw stereo file. Use [the exact sample layout](docs/testing.md#program-material) and check the displayed peak. Test and file formats have [fixture coverage](docs/performance.md). Live evidence is separate.

Use `ae7 pcm speaker 5.1 RL` to preview a temporary [isolated analog speaker trial](docs/testing.md#analog-speakers). The ordinary six-channel test requires an existing manual 5.1 speaker route. Both check the reported channel map before playing.

For [optical output](docs/testing.md#optical-output), preview stereo with `ae7 pcm test digital`. Playback requires a confirmed PCM receiver. `ae7 pcm optical ac3 stereo FILE` inspects preframed data. The normal build has no qualified decoder and refuses encoded transmission.

For an [input check](docs/testing.md#named-inputs-and-recordings), `ae7 pcm meter mic 48000 S16_LE 48000` previews one second of metering. Only `pcm record SOURCE NEW_FILE RATE FORMAT FRAMES` can save captured samples. It needs explicit terminal confirmation and a new destination.

For latency work, `ae7 pcm measure line left uncalibrated idle` previews a one-second [analog loopback measurement](docs/testing.md#analog-loopback). It needs an external attenuated loopback, a verified Line In route and separate operator permission. A simulated delay is the only measurement evidence so far.

For desktop apps, this Mint system calls the output **HDA Creative Analog Stereo** and the port **Line Out / Headphones**. The profile is **Analog Stereo Duplex**. The desktop reported that headphone port unavailable even though the native test reached the module. Desktop policy can change the hardware route. The CLI leaves desktop defaults alone.

### Compare an existing desktop session

The optional `ae7-desktop` executable compares an explicit [PipeWire snapshot](docs/testing.md#3-optional-desktop-comparison) with read-only ALSA state. In Bash or Zsh, from the checkout and an already running PipeWire session, use

```sh
make desktop
set -o pipefail
pw-dump --no-colors | ./build/ae7-desktop --compare
```

The comparison reports device, profile, port and direct stream-link information for the matching AE-7 only. A port label may disagree with the native selector. Verify the physical path independently. Keep the snapshot private. The command starts no service and changes no default.

## Save and review an EQ profile

The first command creates a new JSON file containing the ten raw band values. The second previews the differences on the current AE-7. Neither command changes the mixer.

```sh
./build/ae7 profile save-eq my-eq.json
./build/ae7 profile load-eq my-eq.json
```

Review the [profile limits](docs/testing.md#eq-profiles) before applying. The v1 file excludes the preset, processing switches, gain, volume and route. A [separate v2 listening profile](docs/testing.md#eq-profiles) can include three processing switches. For a [reversible comparison](docs/testing.md#processing-comparisons), select a connector, purpose, spatial renderer and one trial. Any profile that enables card surround requires the explicit `card` renderer. No DSP response or equipment preset has been acoustically qualified.

## Development and verification

| Command | Scope |
| --- | --- |
| `make test` | Blood tests, CLI fixtures, trace checks, corpus tooling and offline kernel regressions. Uses Python 3 and Clang 19. |
| `make check-docs` | Compare the CLI, manual and guide, check local links, audit the research index and report missing release evidence. Runs in `make test`. |
| `make lint` | Blood type, ownership and lint checks |
| `make isolation` | Live read-only status with isolated sockets, dependency inspection and strace |
| `make isolation-previews` | Read-only hardware previews with operation-specific trace checks |
| `make isolation-fixtures` | Simulated applications under strace in a private bubblewrap namespace |
| `make test-desktop` | Optional adapter fixtures with multiple cards and missing or inconsistent snapshots |
| `pw-dump --no-colors \| make isolation-desktop` | Compare the adapter under trace with native status before and after. Use an existing session with `pipefail`. |
| `make reproducible` or `make reproducible-desktop` | Compare clean CLI builds and archives in separate trees and caches, optionally including the adapter |
| `make test-desktop-package` and `make package-desktop` | Check and build the independent desktop archive |
| `make qualification` and `make qualification-desktop` | Report [release evidence gaps](docs/compatibility.md#qualification) for each executable |
| `make test-package` and `make package` | Compare and build [local Debian archives](packaging/README.md) without installing |

Read the [design and milestones](docs/design.md) and [hardware guide](docs/testing.md). The source tree includes two separate CA0132 candidate fixes under `kernel/`, documented in `docs/kernel.md`. The development package includes neither kernel changes nor firmware. There is no graphical panel yet.

In the development checkout, see `CONTRIBUTING.md`, `docs/specs/handoff.md` and `docs/specs/progress.md` for build, contribution and evidence procedures. Use `python3 -B tools/corpus.py search compression` to query the research index offline. See [headphone quality](docs/headphone-quality.md) for the DT 1990 PRO 250 Ω with Dekoni Audio Elite Velour pads. Use the compatibility matrix for tested features.

[MIT license](LICENSE) for original project code and documentation. The Linux patches follow the upstream driver's GPL-2.0-or-later license. This project is unaffiliated with Creative.
