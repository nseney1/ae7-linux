"""Optional offline experiment. No sound imports, scheduler in this build only."""
import argparse
import json
import os
from pathlib import Path
import resource
import shutil
from statistics import median
import subprocess
import tempfile
import time


ROOT = Path(__file__).resolve().parents[1]
MODES = ("serial", "pool")


def build(root):
    shutil.copytree(ROOT / "src", root / "src")
    shutil.copyfile(ROOT / "build/version.blood", root / "src/version.blood")
    main = root / "src/main.blood"
    original, entry, _ = main.read_text().partition("pub fn main() -> u8 {")
    if not entry:
        raise ValueError("review the program entry point")
    main.write_text(original + (ROOT / "tests/batches.blood.in").read_text()
                    + (ROOT / "tests/analysis_workers.blood.in").read_text())
    manifest = (ROOT / "package.blood").read_text()
    for before, after in ((".Random]", ".Random, .Scheduler]"),
                          ('"getuid"]', '"getuid", "clock_gettime"]'),
                          ('libs: ["asound"]', "libs: []")):
        if manifest.count(before) != 1:
            raise ValueError("review the disposable worker trial manifest")
        manifest = manifest.replace(before, after)
    (root / "package.blood").write_text(manifest)
    binary = root / "trial"
    subprocess.run(["blood", "build", "--offline", "-o", binary],
                   cwd=root, check=True, timeout=150, stdout=subprocess.PIPE,
                   env=dict(os.environ, BLOOD_CPU="generic", BLOOD_CC="clang-19", BLOOD_OFFLINE="1"))
    info = subprocess.check_output(["readelf", "-W", "--dyn-syms", "-d", binary],
                                   timeout=5, text=True)
    if "snd_" in info or "libasound" in info:
        raise ValueError("worker trial must have no sound imports")
    return binary


def trial(binary, mode, count):
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    start = time.perf_counter_ns()
    result = subprocess.run([binary, mode, str(count)], timeout=10, capture_output=True, text=True)
    wall = (time.perf_counter_ns() - start) / 1e6
    after = resource.getrusage(resource.RUSAGE_CHILDREN)
    # Require all three exact lags in the original order, even for a repeated batch.
    if result.returncode or result.stderr or result.stdout != "0 96 4800\n" * count:
        raise ValueError(f"worker trial disagreed for {mode} {count}: {result!r}")
    return {"wall_ms": wall, "cpu_ms": (after.ru_utime - before.ru_utime +
                                         after.ru_stime - before.ru_stime) * 1000,
            "voluntary": after.ru_nvcsw - before.ru_nvcsw,
            "involuntary": after.ru_nivcsw - before.ru_nivcsw}


def compare(binary, count, runs):
    samples = []
    for i in range(runs + 2):
        modes = MODES if i % 2 == 0 else reversed(MODES)
        pair = {mode: trial(binary, mode, count) for mode in modes}
        if i >= 2:
            samples.append(pair)
    row = {"sets": count, "pairs": runs}
    for mode in MODES:
        row[mode] = {key: round(median(pair[mode][key] for pair in samples), 4)
                     for key in samples[0][mode]}
    for key in ("cpu_ms", "wall_ms"):
        row[f"pool_lower_{key}"] = sum(pair["pool"][key] < pair["serial"][key]
                                      for pair in samples)
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=int, default=30)
    args = parser.parse_args()
    if not 4 <= args.runs <= 100 or args.runs % 2:
        parser.error("use an even number of runs from 4 to 100")
    if os.path.lexists("/dev/snd"):
        parser.error("worker trial requires an environment without /dev/snd")
    with tempfile.TemporaryDirectory() as tmp:
        binary = build(Path(tmp))
        print(json.dumps([compare(binary, n, args.runs) for n in (1, 32)], indent=2))


if __name__ == "__main__":
    main()
