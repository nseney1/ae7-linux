"""Build the same CLI with a simulated receiver and both sound interfaces.

No runtime switch or environment variable can qualify a production receiver.
The test program contains the stream and control doubles as linked objects.
"""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


def build(output=Path("build/ae7-receiver-test"), *, overlay=None):
    changes = {"audio": overlay} if callable(overlay) else overlay
    with tempfile.TemporaryDirectory() as tmp:
        build_in(Path(tmp), output, changes=changes)


def build_in(root, output, *, changes=None):
    """Build in a fresh private source directory, retaining all debug data."""
    output = output.resolve()
    shutil.copytree("src", root / "src", ignore=shutil.ignore_patterns("receiver.blood"))
    shutil.copyfile("tests/receiver.blood.in", root / "src/receiver.blood")
    shutil.copyfile("build/version.blood", root / "src/version.blood")
    for module, edit in (changes or {}).items():
        if module not in ("audio", "optical"):
            raise ValueError("unexpected linked fixture module")
        path = root / "src" / (module+".blood")
        path.write_text(edit(path.read_text()))
    manifest = Path("package.blood").read_text()
    link = 'Link { libs: ["asound"] }'
    if manifest.count(link) != 1:
        raise ValueError("review the test-only sound library linkage")
    for name in ("pcm.c", "sound.c"):
        shutil.copyfile(Path("tests") / name, root / name)
    (root / "package.blood").write_text(manifest.replace(
        link, 'Link { c_sources: ["pcm.c", "sound.c"], libs: ["asound", "dl"] }'))
    subprocess.run(["blood", "build", "--offline", "--symbols", "-o", output], cwd=root,
                   env=dict(os.environ, BLOOD_OFFLINE="1", BLOOD_CPU="generic", BLOOD_CC="clang-19"),
                   check=True, timeout=150)
    # Confirm the test executable itself defines the simulated boundaries.
    symbols = subprocess.check_output(["nm", "--defined-only", output], timeout=5, text=True)
    defined = {line.split()[-1] for line in symbols.splitlines() if line.split()}
    required = {"snd_ae7_receiver_channels", "snd_pcm_open_lconf", "open", "ioctl",
                "snd_pcm_writei", "snd_pcm_readi", "snd_pcm_state", "snd_pcm_drain", "snd_pcm_drop"}
    if required - defined:
        raise ValueError(f"missing linked test doubles {required - defined}")


if __name__ == "__main__":
    build()
