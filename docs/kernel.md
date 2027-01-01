# CA0132 mixer defects on the AE-7

**Both fixes are candidates. Neither is installed.** The stock observations below came from Mint 22.3 with kernel `7.0.0-56-generic` and ALSA 1.2.11. The patches follow the [upstream driver's GPL-2.0-or-later license](https://github.com/torvalds/linux/blob/v7.0/sound/hda/codecs/ca0132.c#L1). The separate checkers and project code retain the [MIT license](../LICENSE). Neither patch has contributor sign-off or has been submitted.

## Wedge Angle readback

Both `ae7 status` and an independent `amixer` control query returned **10** for `Wedge Angle Capture Volume`. The same control advertises an integer range of **20 to 180** in steps of one. This is a control readback defect. The actual microphone response and DSP angle remain unknown.

Linux [identifies Wedge Angle as a Voice Focus control](https://codebrowser.dev/linux/linux/sound/hda/codecs/ca0132.c.html#318). The [getter returns a cached angle](https://github.com/torvalds/linux/blob/v7.0/sound/hda/codecs/ca0132.c#L4229-L4253). The [setter caches the supplied angle](https://github.com/torvalds/linux/blob/v7.0/sound/hda/codecs/ca0132.c#L4255-L4275) and subtracts the minimum only when indexing a DSP table. But [initialization stores the table index](https://github.com/torvalds/linux/blob/v7.0/sound/hda/codecs/ca0132.c#L4408-L4416) for the intended 30-degree default. This explains the reported 10.

In the source tree, `kernel/0001-ca0132-wedge-angle.patch` initializes the cache to 30 degrees. It leaves DSP programming, write behavior and range metadata unchanged. The code is shared by CA0132 devices exposing this control. Test other affected cards before submission. Never write the mixer to hide this symptom.

## Input Source choices

The live AE-7 status report included this control.

```text
MIXER[0,0,0] Input Source = Microphone  ENUMERATED count=1 rw [Microphone | Line In | Front Microphone]
```

The [Linux v7.0 callbacks](https://github.com/torvalds/linux/blob/v7.0/sound/hda/codecs/ca0132.c#L5909-L5957) and [upstream callbacks at 60033c8d](https://github.com/torvalds/linux/blob/60033c8dd82da88b3dc7bfdd0895dfcea7017078/sound/hda/codecs/ca0132.c#L5956-L6004) match the Ubuntu source. Its info callback at line 5950 always lists all three choices. The put callback at line 5973 limits the AE-7 to the first two and returns without changing the selection for the third. Disassembly of the installed module confirmed the different limits. No live selection was attempted.

The source patch `kernel/0002-ca0132-ae7-input-source.patch` shares the model-specific count between both callbacks. The first two indices stay unchanged. Verify that other CA0132 models with a front panel input still list all three. The [SB1521 uses the shared mic/line jack](https://support.creative.com/kb/ShowArticle.aspx?sid=200221). Its microphone paths still require physical testing.

## Read-only regression

Run from the project root. Test the checkers offline first.

```bash
python3 kernel/test_wedge.py
python3 kernel/test_input.py
```

The following commands query the live card through the public status interface. Both checkers read only stdin. Exit 1 indicates a mismatch and exit 2 indicates missing, ambiguous or unexpected control data.

```bash
set -o pipefail
build/ae7 status | python3 kernel/check_wedge.py
build/ae7 status | python3 kernel/check_input.py
```

The stock input list fails the check. A pass requires exactly `Microphone` then `Line In` with a current value in that list. This checks metadata only.

The stock angle produces `Wedge Angle 10 outside 20..180`. A saved mixer setting can mask the initialization defect. A passing range check alone cannot verify the patch.

On a separately approved test boot, **before** any mixer client restores settings, use the stricter check. It requires the initial value 30. Compare stock and patched results under the same conditions.

```bash
set -o pipefail
build/ae7 status | python3 kernel/check_wedge.py --fresh
```

## Source and build evidence

The installed module belongs to `linux-modules-7.0.0-56-generic` from `linux-hwe-7.0` version `7.0.0-56.56~24.04.1`. The Ubuntu original archive and distribution diff matched the SHA-256 entries in the [Ubuntu source descriptor](https://archive.ubuntu.com/ubuntu/pool/main/l/linux-hwe-7.0/linux-hwe-7.0_7.0.0-56.56~24.04.1.dsc). The reconstructed `sound/hda/codecs/ca0132.c` has SHA-256 `c22e36b3a08d920f989f44897688c1cb67bbdb51b5fb6d744a38071d02c0461c`. Line 4434 still initializes the cache to 10. Disassembly of the installed module confirmed that same value.

`git apply --check --whitespace=error-all` passed for each candidate alone and together on the Ubuntu source, [Linux v7.0](https://github.com/torvalds/linux/blob/v7.0/sound/hda/codecs/ca0132.c#L4413-L4414) and [upstream commit 60033c8d](https://github.com/torvalds/linux/blob/60033c8dd82da88b3dc7bfdd0895dfcea7017078/sound/hda/codecs/ca0132.c#L4435-L4436). Both upstream revisions still contained both mismatches.

For the Ubuntu object check, a temporary copy of the codec source and headers retained the `sound/hda/codecs` and `sound/hda/common` layout. Its local `codecs/Kbuild` used only these entries from the kernel build rules.

```make
subdir-ccflags-y += -I$(src)/../common
snd-hda-codec-ca0132-y := ca0132.o
obj-m += snd-hda-codec-ca0132.o
```

With `scratch` set to the absolute path of that disposable tree, check applicability on the stock copy from the project root. This command leaves the copy unchanged.

```bash
git -C "$scratch" apply --check --whitespace=error-all \
  "$PWD/kernel/0001-ca0132-wedge-angle.patch" "$PWD/kernel/0002-ca0132-ae7-input-source.patch"
```

Compile the stock object. Repeat the build after applying the candidates to the disposable copy only.

```bash
make -C /lib/modules/7.0.0-56-generic/build M="$scratch/sound/hda/codecs" CC=gcc-13 ca0132.o
```

The stock object, each patch individually and the combined changes compiled. Kbuild warned that the installed GCC 13.3.0 package revision differed from the kernel builder's (`.2` versus `.1`) and reported a pahole version mismatch (0 versus 125). Disassembly showed the initial cache store change from 10 to 30 and a model-specific count passed to `snd_ctl_enum_info`. See the subsequent link checks below.

### Repeating the isolated link check

On 2026-12-31 UTC the installed package and both archive hashes matched again. The [v7.0 file](https://raw.githubusercontent.com/torvalds/linux/v7.0/sound/hda/codecs/ca0132.c) matched the original Ubuntu archive byte for byte. Upstream master still resolved to [60033c8dd82da88b3dc7bfdd0895dfcea7017078](https://github.com/torvalds/linux/blob/60033c8dd82da88b3dc7bfdd0895dfcea7017078/sound/hda/codecs/ca0132.c). The Ubuntu distribution diff modifies both the codec and `sound/hda/common/hda_local.h`. Use the patched distribution source as input, without either project candidate.

From the checkout root, set `ubuntu` to that Ubuntu source root and `release` and `upstream` to the two upstream codec files. The offline verifier `kernel/verify_candidates.py` checks their pinned SHA-256 digests, leaves the inputs alone and applies each change only in separate scratch directories. Omit `--link` to run the nine applicability checks alone.

```sh
python3 kernel/test_candidates.py
python3 kernel/verify_candidates.py --ubuntu "$ubuntu" --release "$release" --upstream "$upstream" --link
```

All nine checks passed again on 2027-01-01 UTC against the same pinned source files. Stock, Wedge only, Input only and both candidates each passed Kbuild compilation, MODPOST and linking of `snd-hda-codec-ca0132.ko` against the installed 7.0.0-56 headers. Module name, license and vermagic matched installed stock in every case. GCC and pahole warnings remained as above. Kbuild skipped BTF generation because the header tree lacks `vmlinux`. The verifier discards the temporary modules. Installation, loading, pre-restore boot checks, suspend/resume and other models still require separate approval and testing.

### Filter and EQ follow-up

In the matched source, `ae5_sound_filter_get` reads a cached index. Index 0 means Slow Roll Off (0xa0). The last type-2 write to group 0x48, target 0x07 in `ae7_setup_defaults` uses 0x80, the Fast Roll Off entry. Compare the [table](https://github.com/torvalds/linux/blob/v7.0/sound/hda/codecs/ca0132.c#L779-L790), [callbacks](https://github.com/torvalds/linux/blob/v7.0/sound/hda/codecs/ca0132.c#L5872-L5901) and [setup](https://github.com/torvalds/linux/blob/v7.0/sound/hda/codecs/ca0132.c#L8357-L8423). The cache is zero-initialized and only the put callback explicitly assigns this field. Actual filter response, early restore and resume behavior remain unknown. Do not infer the applied filter from this discrepancy or issue a corrective write.

The preset setter writes DSP parameters and updates `eq_preset_val` on success. The band setter maintains a different `cur_ctl_vals` cache and skips equal values. Neither invalidates the other's readback. Compare [preset writes](https://github.com/torvalds/linux/blob/v7.0/sound/hda/codecs/ca0132.c#L6142-L6182) with [band writes](https://github.com/torvalds/linux/blob/v7.0/sound/hda/codecs/ca0132.c#L4325-L4345). Reproduce both orders with a repeatable signal before proposing changes. A saved label or successful restoration of control values cannot establish the effective transfer function.

### Speaker crossover and delay

The matched Ubuntu driver's `ca0132_alt_surround_set_bass_redirection` uses `spec->xbass_xover_freq` at line 4632 when enabling redirection. The speaker slider instead reads and updates `spec->bass_redirect_xover_freq` and sends its selected value directly. Compare the [v7.0 enable path](https://github.com/torvalds/linux/blob/v7.0/sound/hda/codecs/ca0132.c#L4593-L4618), [output selection](https://github.com/torvalds/linux/blob/v7.0/sound/hda/codecs/ca0132.c#L4861-L4866) and [slider](https://github.com/torvalds/linux/blob/v7.0/sound/hda/codecs/ca0132.c#L5688-L5715) with [upstream enable](https://github.com/torvalds/linux/blob/60033c8dd82da88b3dc7bfdd0895dfcea7017078/sound/hda/codecs/ca0132.c#L4615-L4640) and [upstream slider](https://github.com/torvalds/linux/blob/60033c8dd82da88b3dc7bfdd0895dfcea7017078/sound/hda/codecs/ca0132.c#L5736-L5761). The [full-range helper](https://github.com/torvalds/linux/blob/v7.0/sound/hda/codecs/ca0132.c#L4548-L4591) uses the rear flag for center/LFE too.

This is a **source discrepancy**. Both crossover controls read 8 on the stock AE-7 with redirection off. No differing settings or physical response were tested. The fixture reproduces disagreement and checks that a re-selection requiring the ambiguous setting is refused. To investigate on separately approved equipment, measure the front, rear and LFE feeds with distinct crossovers, compare direct slider change with re-enabling redirection and reselecting output, then check return and cold initialization. Capture independent control readback alongside the measured filter response. No third patch is proposed without direct evidence.

The [speaker tuning initializer](https://github.com/torvalds/linux/blob/v7.0/sound/hda/codecs/ca0132.c#L7700-L7747) programs six default DSP delays for AE-7 using the AE-5 table. No corresponding distance or delay element appeared in the real ALSA inventory. Internal request identifiers do not establish a supported userspace adjustment path.
