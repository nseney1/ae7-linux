# Comparing a frozen stereo analysis scope

**2027-01-01 UTC, Q17.** The [scope tool](../../../tests/quality_scope.py) is a checkout-only consistency check for one device-free feature in a pair of development packages. It deliberately returns `release=false` and `publication_authorized=false`, even on complete synthetic input. It adds no fields to the [native ledger](../qualification.json) and supplies no qualification, installation or publication authority.

## What the plan binds

* Use a reviewed clean revision, Git tree, [input digest](../progress.md#inputs-and-offline-verification), Blood 0.0.29, Clang 19.1.1, generic target and ALSA 1.2.11. Check these independently. The tool trusts the supplied source and build identifiers. A matching hash alone does not prove build provenance or that a measurement took place.
* Supply only the two known local executables and their trusted local Debian archives for this revision. The [artifact check](../../../tests/quality_packages.py) reads nonempty regular files with a final no-follow open and checks file identity across the read. The limits are 64 MiB per executable and 8 MiB per archive. It runs `readelf` and `dpkg-deb` on private copies. With the existing `dpkg-shlibdeps` and `dpkg-gencontrol` it computes the expected control file, including minimum dependencies, descriptions, maintainer and installed size, from the checked-out packaging sources and the expected files in a temporary directory. Check every byte in both control entries. Debian’s `md5sums` list is package metadata only. Use SHA-256 for content and artifact comparisons. This profile assumes the same local Debian tools and library metadata used in the builds. It never runs an input program, installs a package, loads a plug-in from a record or interprets evidence as shell text.
* For each package compare name, version, architecture, libraries and dependencies. Check expected modes and ownership with the native [archive inspector](../../../tests/package_lifecycle.py). Check the full installed file list and the SHA-256 of each expected file, including the executable itself, compressed manual, changelog, guides, project license, copyright and the three Blood notices. The CLI links libasound, libc and libm. The adapter links libasound and libc. Keep both independent [package tests](../../../packaging/test_package.py), the independent builds and the separate licensing review. The original work uses MIT terms. Neither package distributes a kernel component. Linux terms stay separate.
* On the CLI only, freeze the order of the signed PCM snapshot, exact energy and v1 summary, channel order, valid and container widths, rates, maximum duration, empty processing list, original synthetic reference rights and digital scope. Include only Q01 and Q02 with the two named methods and the complete [26-case grid](analysis-grid.md). Identify the unshipped probe separately. None of Q03–Q16 is an advertised transformation or live guarantee.
* Retain every mandatory native cell for **both** components under the [schema 2 inventory](../../../tests/qualification.py). The plan includes the platform and target kernel, both environments and the union of additional CLI routes, plus explicit exclusions. This profile accepts a pending kernel or a numeric Ubuntu-style generic kernel release. A pending kernel leaves missing cells. The per-component coverage digest is the SHA-256 of the ordered coordinate tuples (platform, kernel, environment, route, test) in compact JSON, sorted lexicographically. It covers passed and missing cells together. Source, executable and archive hashes accompany each scope. The native rules still require exact archive matches for package and release rows.
* Preserve the original plan bytes. On check, use an independently held SHA-256. Count additional routes from a matching plan, the native declarations and any extra requested routes. A dropped flag cannot remove a condition. Adding a route outside the frozen scope invalidates the match. Keep the observations and their independently retained hashes separate from the plan so that losing the last trial remains detectable.

## Reproduce

Run the following only from the ordinary, device-free checkout. The first command builds temporary packages for the tests and never installs them. For the second procedure, use the base pair under the fresh rehearsal directory returned by the independent [package checks](../../../packaging/README.md). Preserve other package and trial files. Obtain an independent hash for the energy probe from a prior [generated run](analysis-grid.md#reproduce-and-check). Recreate the plan when any source, algorithm, toolchain, binary, package, setting, platform, route or method changes.

```sh
set -e
test "$(id -u)" -ne 0
test ! -e /dev/snd
BLOOD_JOBS=2 make test-quality-packages
```

Supply the reviewed values for `revision`, `tree`, `inputs`, `probe`, `rehearsal` and `native_sha`. The native digest covers the ledger bytes for this comparison. Pass any advertised additions to the planning invocation with repeated `--include ROUTE` arguments. Do not silently add or omit a product claim.

```sh
set -eo pipefail
test ! -e /dev/snd
test "$(id -u)" -ne 0
test -z "$(git status --porcelain)"
test "$(git rev-parse HEAD)" = "$revision"
test "$(git rev-parse 'HEAD^{tree}')" = "$tree"
version=$(dpkg-parsechangelog -lpackaging/debian/changelog -S Version)
scope_check() {
    python3 -B tests/quality_scope.py \
      --source "$revision" "$tree" "$inputs" --probe "$probe" \
      --cli build/ae7 "$rehearsal/ae7-linux_${version}_amd64.deb" \
      --desktop build/ae7-desktop "$rehearsal/ae7-linux-desktop_${version}_amd64.deb" \
      --native docs/specs/qualification.json "$native_sha" "$@"
}
plan=$(mktemp build/quality-plan-XXXXXXXX)
scope_check --plan >"$plan"
sha256sum "$plan"
```

Review and retain the exact plan and `plan_sha`. For each measurement preserve the two-method [run history](measurement.md#proposed-evidence-format), the independent grid, failing cases and missing work. Keep their paths and original hashes in `history_file`, `history_sha`, `grid` and `grid_sha`. Do not derive expected hashes from a later copy under test. An empty or truncated file from a failed command is no evidence of success.

```sh
scope_check --check "$plan_sha" \
  --history "$history_file" "$history_sha" --matrix "$grid" "$grid_sha" <"$plan"
```

Exit 0 on check means that the supplied scope, both native inventories, history and grid all match. A valid comparison with a missing, stale, changed or nonpassing result exits 1. Invalid arguments, unreadable inputs, invalid records, unsupported packages and output failure exit 2. The native ledger has its existing 4 MiB limit. Each other JSON input is limited to 65536 bytes. Validate reviewed records only, preserve all outcomes and keep private information out of artifacts. The tool returns numbers and controlled names. It cannot prove the accuracy of free-form native notes, human review, redistribution rights or completeness of an independently supplied hash list.

## Tests and limitations

Before the `make` target was registered, `make -n test-quality-packages` exited 2. The [public tests](../../../tests/quality_scope_tests.py) first failed because there was no joint checker. They construct a temporary native ledger from the existing checker’s listed gaps, label the observations as fixtures and use the two real development archives. With all 100 CLI and 58 adapter cells populated in that disposable ledger, the comparison succeeds only if both quality methods and all 26 numerical cases match. A missing Q02 row, one changed energy unit, an unacknowledged timeout or a lost final pass blocks it. A changed license, extraneous payload, invalid dependency, component swap, changed kernel, stale release archive, future record, re-ordered method, physical calibration claim or withdrawn rights cannot qualify the requested combination.

Two later controls found a misleading native subtotal when omitting the optional-route flag and acceptance of the CLI hash as a measurement probe. The revised check retains an explicitly planned optical PCM route even without the flag. Against a base-only synthetic matrix it reports 20 missing cells, comprising 16 route cells and four new release decisions. It also rejects a probe matching a shipped component.

The first metadata checks refused replacement of libasound with a duplicate libc requirement but incorrectly accepted an extra `Pre-Depends`, an altered checksum list and a missing list. Requiring exact field names still accepted a changed version bound, contact, installed size and description. The final comparison regenerated the control files independently and refused all eight variants with exit 2 and only `invalid quality scope` on stderr. The 10 tests include unchanged positive controls. No fixture record was added to the real ledger. See the [run record](evidence.md) for actual development results and the [distribution protocol](measurement.md#distribution) for outstanding gates.
