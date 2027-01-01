"""Build a disposable offline entry point with production Blood modules."""
import os
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def prefix(name, marker):
    source = (ROOT / f"tests/{name}.blood.in").read_text()
    if source.count(marker) != 1:
        raise ValueError(f"review the {name} fixture before sharing")
    return source.partition(marker)[0]


def build(root, name, *, stderr=None):
    shutil.copytree(ROOT / "src", root / "src")
    shutil.copyfile(ROOT / "build/version.blood", root / "src/version.blood")
    main = root / "src/main.blood"
    original, entry, _ = main.read_text().partition("pub fn main() -> u8 {")
    if not entry:
        raise ValueError("review the program entry point")
    body = (ROOT / f"tests/{name}.blood.in").read_text()
    if name == "response":
        body = prefix("resample", "// analysis_source validates") + body
    if name in ("file_spectrum", "convolution", "response"):
        body = (ROOT / "tests/radix2.blood.in").read_text() + body
    if name == "stages":
        from reader_build import reader
        source = (root / "src/samples.blood").read_text()
        body = (prefix("batches", "@derive(std.Json)") + reader(source, False)
                + reader(source, True) + body)
    if name == "dynamics":
        body = (ROOT / "tests/lookahead.blood.in").read_text() + body
    if name == "restoration":
        body = (ROOT / "tests/adaptive.blood.in").read_text() + body
    if name == "overlap":
        body = prefix("adaptive", "// On full +/-1") + body
    if name == "filter":
        body = (prefix("peaks", "priv fn peak_trial(")
                + (ROOT / "tests/quantize.blood.in").read_text()
                + (ROOT / "tests/seating.blood.in").read_text()
                + (ROOT / "tests/decay.blood.in").read_text()
                + (ROOT / "tests/bass.blood.in").read_text() + body)
    if name == "loudness":
        # A second reading follows rounding, without any export interface.
        body = (prefix("resample", "priv fn conversion(")
                + prefix("peaks", "priv fn peak_trial(")
                + prefix("dynamics", "priv fn static_change(")
                + (ROOT / "tests/quantize.blood.in").read_text()
                + (ROOT / "tests/target.blood.in").read_text() + body)
    if name == "export":
        # Share the typed plan and the byte-preserving integer renderer.
        body = prefix("render", "priv fn extent(") + body
        body = (ROOT / "tests/quantize.blood.in").read_text() + body
    if name == "render":
        # The file sink includes none of the processing stages.
        body = (prefix("filter", "priv fn filter_trial(")
                + prefix("dynamics", "priv fn trial(")
                + prefix("resample", "priv fn conversion(")
                + prefix("peaks", "priv fn peak_trial(")
                + (ROOT / "tests/quantize.blood.in").read_text()
                + (ROOT / "tests/chain.blood.in").read_text() + body)
    main.write_text(original + body)
    manifest = (ROOT / "package.blood").read_text()
    if name == "stages":
        manifest = manifest.replace('"getuid"]', '"getuid", "clock_gettime"]')
    (root / "package.blood").write_text(manifest.replace('libs: ["asound"]', 'libs: []'))
    binary = root / name
    subprocess.run(["blood", "build", "--offline", "-o", binary], cwd=root,
                   env=dict(os.environ, BLOOD_CPU="generic", BLOOD_CC="clang-19",
                            BLOOD_OFFLINE="1"), stdout=subprocess.PIPE, stderr=stderr, check=True, timeout=150)
    info = subprocess.check_output(["readelf", "-W", "--dyn-syms", "-d", binary],
                                   timeout=5, text=True)
    if "snd_" in info or "libasound" in info:
        raise ValueError("offline test executable has sound imports")
    return binary
