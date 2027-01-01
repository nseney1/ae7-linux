"""Build a disposable offline entry point with production Blood modules."""
import os
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def build(root, name):
    shutil.copytree(ROOT / "src", root / "src")
    shutil.copyfile(ROOT / "build/version.blood", root / "src/version.blood")
    main = root / "src/main.blood"
    original, entry, _ = main.read_text().partition("pub fn main() -> u8 {")
    if not entry:
        raise ValueError("review the program entry point")
    body = (ROOT / f"tests/{name}.blood.in").read_text()
    if name == "loudness":
        # Include the same bounded stereo converter, without its test CLI.
        shared, marker, _ = (ROOT / "tests/resample.blood.in").read_text().partition("priv fn conversion(")
        if not marker:
            raise ValueError("review the test converter entry point")
        body = shared + body
    main.write_text(original + body)
    manifest = (ROOT / "package.blood").read_text()
    (root / "package.blood").write_text(manifest.replace('libs: ["asound"]', 'libs: []'))
    binary = root / name
    subprocess.run(["blood", "build", "--offline", "-o", binary], cwd=root,
                   env=dict(os.environ, BLOOD_CPU="generic", BLOOD_CC="clang-19",
                            BLOOD_OFFLINE="1"), stdout=subprocess.PIPE, check=True, timeout=150)
    info = subprocess.check_output(["readelf", "-W", "--dyn-syms", "-d", binary],
                                   timeout=5, text=True)
    if "snd_" in info or "libasound" in info:
        raise ValueError("offline test executable has sound imports")
    return binary
