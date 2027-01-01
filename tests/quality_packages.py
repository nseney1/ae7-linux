"""Inspect explicit local development artifacts, without running or installing them."""
import gzip
import hashlib
import os
from pathlib import Path
import re
import subprocess
import tempfile

from package_lifecycle import checked, manifest
from qualification import PROGRAMS, ROOT
from quality_evidence import regular, require


BLOOD = Path(os.environ.get("BLOOD_ROOT", Path.home() / ".blood/toolchains/v0.0.29"))
NOTICES = ("LICENSE", "THIRD-PARTY-NOTICES.md", "UNICODE-LICENSE.txt")
GUIDES = ("compatibility", "design", "testing", "headphone-quality", "performance", "kernel", "commands",
          "audio/README", "audio/signal", "audio/codecs", "audio/dynamics", "audio/listening",
          "audio/engineering", "audio/restoration", "audio/evidence")
CHANGELOG = ROOT / "packaging/debian/changelog"


def sha256(raw):
    return hashlib.sha256(raw).hexdigest()


def payload(component, executable, package, changes):
    """Construct the expected file set from this checkout and its toolchain."""
    name = PROGRAMS[component]
    doc = Path("usr/share/doc") / package
    license_text = regular(ROOT / "LICENSE")
    notices = {"copyright": license_text, "LICENSE": license_text}
    notices.update({"blood/"+n: regular(BLOOD / n) for n in NOTICES})
    installed = {doc / n: value for n, value in notices.items()}
    installed[Path("usr/bin") / name] = executable
    manual = regular(ROOT / f"packaging/man/{name}.1")
    installed[Path(f"usr/share/man/man1/{name}.1.gz")] = gzip.compress(manual, compresslevel=9, mtime=0)
    installed[doc / "changelog.gz"] = gzip.compress(changes, mtime=0)
    if component == "cli":
        for relative in ("README.md", "packaging/README.md", *(f"docs/{g}.md" for g in GUIDES)):
            installed[doc / relative] = regular(ROOT / relative)
    else:
        installed[doc / "README.md"] = regular(ROOT / "integration/README.md")
    return installed, {k: sha256(v) for k, v in notices.items()}


def metadata(folder, package, exe, contents):
    """Compute the control bytes from known paths without extracting the supplied archive."""
    root = folder / "layout"
    control = root / "DEBIAN"
    control.mkdir(parents=True)
    rows = []
    for path, data in sorted(contents.items()):
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_bytes(data)
        rows.append(f"{hashlib.md5(data, usedforsecurity=False).hexdigest()}  {path}\n")
    checksums = "".join(rows).encode("utf-8")
    (control / "md5sums").write_bytes(checksums)
    options = dict(cwd=ROOT / "packaging", env=dict(os.environ, LC_ALL="C"))
    variables = f"-T{folder / 'substvars'}"
    checked("dpkg-shlibdeps", variables, exe, **options)
    text = checked("dpkg-gencontrol", f"-p{package}", variables, f"-P{root}",
                   f"-f{folder / 'files'}", "-O", **options)
    return {"md5sums": checksums, "control": text.encode("utf-8")}


def inspect(component, binary, archive):
    name = PROGRAMS[component]
    package = "ae7-linux" if component == "cli" else "ae7-linux-desktop"
    changes = regular(CHANGELOG)
    match = re.match(rb"ae7-linux \(([0-9][0-9A-Za-z.+:~-]*)\) ", changes)
    require(match)
    version = match[1].decode("ascii")
    executable = regular(Path(binary))
    deb = regular(Path(archive), 8*1024**2)
    require(f"ae7-linux {version}\n".encode() in executable)
    contents, notices = payload(component, executable, package, changes)
    files = {path: sha256(data) for path, data in contents.items()}

    # Give the tools only fixed private names and the same bytes we hashed.
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)
        exe = folder / "layout/usr/bin" / name
        controls = metadata(folder, package, exe, contents)
        candidate = folder / "local.deb"
        candidate.write_bytes(deb)
        elf = checked("readelf", "-W", "-hld", exe)
        require("X86-64" in elf and "ld-linux-x86-64.so.2" in elf and
                not re.search(r"\((?:RPATH|RUNPATH)\)", elf))
        needed = sorted(re.findall(r"\(NEEDED\).*?\[([^\]]+)\]", elf))
        require(needed == ["libasound.so.2", "libc.so.6"] + (["libm.so.6"] if component == "cli" else []))
        actual = manifest(candidate, package, stderr=subprocess.PIPE, expected_control=controls)
        require({p: value.hex() for p, value in actual.items()} == files)
        text = controls["control"].decode("utf-8")
        rows = [line.split(": ", 1) for line in text.splitlines() if not line.startswith((" ", "\t"))]
        fields = dict(rows)
        policy = {"Package", "Version", "Architecture", "Maintainer", "Installed-Size", "Depends",
                  "Section", "Priority", "Homepage", "Description"}
        if component == "desktop":
            policy.add("Source")
            require(fields.get("Source") == "ae7-linux")
        require(len(fields) == len(rows) and fields.keys() == policy)
        require(fields["Package"] == package and fields["Version"] == version and fields["Architecture"] == "amd64")
        deps = sorted(fields["Depends"].split(", "))
        require(len(deps) == 2 and all(re.fullmatch(n+r" \(>= [0-9][0-9A-Za-z.+:~-]*\)", dep)
                                       for n, dep in zip(("libasound2t64", "libc6"), deps)))
    return dict(package=package, version=version, binary=sha256(executable), archive=sha256(deb),
                abi="linux-amd64", needed=needed, depends=deps, notices=notices,
                installed={str(p): value for p, value in files.items()})
