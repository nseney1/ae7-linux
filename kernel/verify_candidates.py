# SPDX-License-Identifier: MIT
"""Check both CA0132 patches on pinned inputs. Optional linking is disposable."""
import argparse
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile


KERNEL = "7.0.0-56-generic"
BUILD = Path("/lib/modules") / KERNEL / "build"
CODEC = Path("sound/hda/codecs/ca0132.c")
UBUNTU = "c22e36b3a08d920f989f44897688c1cb67bbdb51b5fb6d744a38071d02c0461c"
RELEASE = "c006040998570768fac73b3abb76da7cfd070066268c3ff68c823e91988da1b7"
UPSTREAM = "c1100ece2a77beef6989e8e0e1400df03b2d3fef8fc6d427c7e22b9e0c09eeb6"
HEADERS = {
    "codecs/ca0132_regs.h": "a29e01d84cf9d79a91fecffb3e2ff58f7023fdf1dfae850964d0b3b30c22d1ab",
    "codecs/generic.h": "9175959750d86f715d15eb2e4c063a95861ed7d737418e9f55843b1af04446d6",
    "common/hda_auto_parser.h": "59c9e34e50f22e36ddc45dc22ca822838104e745884e6841bee73e65876a0716",
    "common/hda_jack.h": "b6af84afebab898958e2a972acab3783ed1849c826961f8333f01bd127572b49",
    "common/hda_local.h": "21b31260451c5fd4868f030cad31b86012acd3e5091caaa39a902d648073d2a9",
}
HERE = Path(__file__).resolve().parent
WEDGE = HERE / "0001-ca0132-wedge-angle.patch"
INPUT = HERE / "0002-ca0132-ae7-input-source.patch"
CASES = {"wedge": [WEDGE], "input": [INPUT], "both": [WEDGE, INPUT]}
KBUILD = """subdir-ccflags-y += -I$(src)/../common
snd-hda-codec-ca0132-y := ca0132.o
obj-m += snd-hda-codec-ca0132.o
"""


def verified(path, expected):
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"expected a regular file: {path}")
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"SHA-256 mismatch: {path}")
    return data


def run(root, *command, capture=False):
    return subprocess.run(
        command, cwd=root, env={"PATH": "/usr/sbin:/usr/bin:/bin", "LC_ALL": "C",
                                "GIT_CEILING_DIRECTORIES": str(root.parent)},
        text=True, stdout=subprocess.PIPE if capture else None, check=True, timeout=180,
    ).stdout


def link(root, headers):
    for name, contents in headers.items():
        dest = root / "sound/hda" / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(contents)
    directory = (root / CODEC).parent
    (directory / "Kbuild").write_text(KBUILD)
    run(root, "make", "-C", BUILD, f"M={directory}", "CC=gcc-13", "modules")
    module = directory / "snd-hda-codec-ca0132.ko"
    for field in ("name", "license", "vermagic"):
        expected = run(root, "modinfo", "-F", field, "snd_hda_codec_ca0132", capture=True)
        actual = run(root, "modinfo", "-F", field, module, capture=True)
        if not expected.strip() or actual != expected:
            raise ValueError(f"module {field} differs from installed stock")
    return hashlib.sha256((directory / "ca0132.o").read_bytes()).hexdigest()


def verify(args):
    trees = {
        "ubuntu": verified(args.ubuntu / CODEC, UBUNTU),
        "v7.0": verified(args.release, RELEASE),
        "60033c8d": verified(args.upstream, UPSTREAM),
    }
    if args.link:
        headers = {name: verified(args.ubuntu / "sound/hda" / name, digest)
                   for name, digest in HEADERS.items()}
        if (BUILD / "include/config/kernel.release").read_text().strip() != KERNEL:
            raise ValueError("kernel build tree does not match the pinned release")
    for name, codec in trees.items():
        for case, patches in CASES.items():
            with tempfile.TemporaryDirectory(prefix="ae7-patch-") as scratch:
                root = Path(scratch)
                (root / CODEC).parent.mkdir(parents=True)
                (root / CODEC).write_bytes(codec)
                run(root, "git", "apply", "--check", "--whitespace=error-all", *patches)
                print(f"{name} {case}: applies", flush=True)
    if args.link:
        for case, patches in {"stock": [], **CASES}.items():
            with tempfile.TemporaryDirectory(prefix="ae7-link-") as scratch:
                root = Path(scratch)
                (root / CODEC).parent.mkdir(parents=True)
                (root / CODEC).write_bytes(trees["ubuntu"])
                if patches:
                    run(root, "git", "apply", "--whitespace=error-all", *patches)
                digest = link(root, headers)
                print(f"ubuntu {case}: linked, stock metadata, ca0132.o SHA-256 {digest}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--ubuntu", type=Path, required=True, help="Ubuntu 7.0.0-56 source root")
    parser.add_argument("--release", type=Path, required=True, help="v7.0 ca0132.c")
    parser.add_argument("--upstream", type=Path, required=True, help="60033c8d ca0132.c")
    parser.add_argument("--link", action="store_true",
                        help="link four Ubuntu modules in scratch, never install or load")
    args = parser.parse_args()
    try:
        verify(args)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f"candidate check: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
