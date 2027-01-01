# Local Debian archives

The native development archive targets amd64 Linux Mint 22.3 and Ubuntu 24.04. It contains the CLI in `/usr/bin/ae7` and documentation, the project license and Blood notices under `/usr/share/doc/ae7-linux/`. It contains no maintainer scripts, configuration, services, firmware or kernel changes. Its `.invalid` contact marks an unreleased local build.

Start with the [command reference](../docs/commands.md) for syntax and the [audio guide](../docs/audio/README.md) for signal quality, compression, capture and listening tests. These Markdown files are installed under `/usr/share/doc/ae7-linux/docs/` and can be read offline. The research index, development specifications and their Python tools stay in the source tree.

Each command has a [section 1 manual page](https://www.debian.org/doc/debian-policy/ch-docs.html#manual-pages) under `/usr/share/man/man1/`. Use `man ae7` or `man ae7-desktop` for the installed command. The packages include compressed manual sources with a zero gzip timestamp. Neither executable requires a manual reader to run.

Run from the repository root with an existing Blood 0.0.29 toolchain, Python 3, Make, binutils and the Debian packaging tools from dpkg and dpkg-dev. For an alternate location, set `BLOOD_ROOT` to the Blood 0.0.29 directory containing the toolchain notices. The default is `$HOME/.blood/toolchains/v0.0.29`.

```sh
make
make test-package
make package
version=$(dpkg-parsechangelog -lpackaging/debian/changelog -S Version)
dpkg-deb --info "build/ae7-linux_${version}_amd64.deb"
dpkg-deb --contents "build/ae7-linux_${version}_amd64.deb"
```

The build reads the first changelog header through `packaging/version.awk` and generates `build/version.blood`. Run `make` before invoking Blood directly on a fresh checkout. `ae7 --version` reports this version without hardware access. The package step reads `build/ae7` and derives shared-library dependencies from the build host with `dpkg-shlibdeps`. Use the same host packaging tools, library metadata, executable and documentation for comparisons. Archive times default to the Debian changelog timestamp or use `SOURCE_DATE_EPOCH` if set.

The tests compare two archive builds in separate directories under different file creation masks. They check dependencies, file lists, owners, modes, checksums and file contents. Extraction goes to a temporary directory and checks the CLI help, version and documentation links. The builder checks the declared architecture, dynamic dependencies, direct ALSA imports and embedded version without executing an arbitrary binary override. This prevents packaging a stale or simulated build by mistake. Use only trusted source inputs. Run `make reproducible` for two independent native builds with separate caches, byte comparisons of binaries and archives, extracted file checks and a changelog update in a temporary tree. Installation, upgrade, removal and hardware behavior require separate tests. Obtain approval before any system installation or removal.

## Optional comparison tool

`make package-desktop` builds `ae7-linux-desktop` separately and installs nothing. Its executable is `/usr/bin/ae7-desktop` and its guide is under `/usr/share/doc/ae7-linux-desktop/`. Neither archive requires the other. The adapter reads an explicit PipeWire snapshot on standard input. It includes no PipeWire client library, daemon, default route or UCM profile. The package builder rejects writable ALSA imports or direct PCM opens in this binary.

Use `make test-desktop-package` to compare both packages' ownership, dependencies, documentation and disjoint file lists. Run `make reproducible-desktop` to build the CLI first without integration sources, reverse component order in the second tree and exercise a version change in both. Each build also checks that one successful timestamp refresh leaves the binary current and byte-identical. The changelog revision is confined to a temporary tree.

Set `AE7_OUT` to a fresh directory to preserve any earlier archive of the same version. Keep development, rehearsal and eventual release artifacts distinct. A settings change, new source hash or archive rebuild can invalidate earlier results. Use `dpkg-deb --field` and `sha256sum` on the files under test.

## Unprivileged checks

Use trusted local builds only. With Linux user namespaces, bubblewrap and dpkg available, build the test sound fixture and prepare two versions of each package. The last line of the reproducibility run prints a new private directory under `build/`. Assign that exact path to `rehearsal` for the subsequent commands.

```sh
make build/sound.so
python3 -B tests/reproducible.py --with-desktop --keep-rehearsal
```

```sh
version=$(dpkg-parsechangelog -lpackaging/debian/changelog -S Version)
python3 -B tests/package_runtime.py "$rehearsal/ae7-linux_${version}_amd64.deb"
python3 -B tests/package_lifecycle.py "$rehearsal"
python3 -B tests/package_lifecycle.py "$rehearsal" --probe-disposable
```

The runtime check compares the CLI binary with the current checkout build. It runs the extracted CLI with the loader, libc, libm and libasound, synthetic sysfs and isolated devices. It exercises real permission denial on a synthetic file and simulated successful status. The lifecycle check defaults to archive inspection. Its probe validates dpkg dry runs and extracts both revisions under a temporary root. It compares native results as the adapter becomes available, disabled, explicitly used and disconnected. No host sound devices, desktop sockets, user files or host dpkg database are visible inside the test.

The original archives must contain root-owned entries with the expected modes. A single-user namespace cannot assign files to system root. The test uses `dpkg-statoverride` from dpkg to map only the validated paths to the ordinary account inside the private database. It checks the mapped owner, permissions and file contents on extraction or installation. Both archives remain unchanged. This rehearsal cannot establish ownership behavior on an installed system.

For the offline analyzer run `BLOOD_JOBS=2 make test-quality-packages` separately as an ordinary user with no sound devices. It builds local test archives and compares the complete installed file set, notices, control files and dependencies with this checkout. It uses the same packaging tools and never installs an archive. Follow `docs/specs/audio-quality/distribution.md` in the checkout to freeze and check the exact development pair, generated comparisons and native inventory. A matching manifest grants no publication approval.

**Obtain separate approval for actual package operations.** The `--run-disposable` variant of the lifecycle check performs one install, upgrade and removal per package in an unprivileged offline namespace. It uses a private tmpfs root and dpkg database, two simulated cards, synthetic defaults and a simulated user profile. It verifies the installed files, versions and independent removal. Archive inspection requires the exact manual for each executable and rejects a missing or swapped page. A successful rehearsal does not establish native installation, upgrades, boot, resume or real audio on either distribution.
