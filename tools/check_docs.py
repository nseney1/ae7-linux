"""Check published command syntax, manual options, versions and local Markdown links offline."""
import argparse
from collections import Counter
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]


def query(command, option):
    try:
        result = subprocess.run([ROOT / "build" / command, option], stdin=subprocess.DEVNULL,
                                capture_output=True, encoding="utf-8", timeout=3)
    except subprocess.TimeoutExpired:
        raise ValueError(f"{command} {option} timed out") from None
    if result.returncode:
        raise ValueError(f"{command} {option} exited {result.returncode}")
    if result.stderr or not result.stdout.startswith(("usage: " if option == "--help" else "ae7-linux ")):
        raise ValueError(f"unexpected {command} {option} response")
    return result.stdout


def version():
    header = (ROOT / "packaging/debian/changelog").read_text(encoding="utf-8")
    match = re.match(r"ae7-linux \(([0-9][0-9A-Za-z.+:~-]*)\) \S+;", header)
    if not match:
        raise ValueError("invalid changelog header")
    return f"ae7-linux {match[1]}\n"


def signatures(command, lines):
    accepted = (command + " ",) if command == "ae7" else (command + " ", "pw-dump ")
    found = Counter(line for line in lines if line.startswith(accepted))
    for line, count in found.items():
        if count != 1:
            raise ValueError(f"duplicate signature: {line}")
    return set(found)


def interface(command, guide):
    help_text = query(command, "--help")
    if query(command, "--version") != version():
        raise ValueError(f"{command}: version disagrees with changelog")
    lines = (line.strip().removeprefix("usage: ").split("  ", 1)[0] for line in help_text.splitlines())
    expected = signatures(command, lines)
    if not expected:
        raise ValueError(f"{command}: empty usage")
    text = (ROOT / guide).read_text(encoding="utf-8")
    listed = signatures(command, re.findall(r"^- `([^`\n]+)`", text, re.MULTILINE))
    if expected - listed:
        raise ValueError(f"{guide}: missing signature: {min(expected - listed)}")
    if listed - expected:
        raise ValueError(f"{guide}: stale signature: {min(listed - expected)}")
    page = ROOT / f"packaging/man/{command}.1"
    manual = page.read_text(encoding="utf-8").replace(r"\-", "-")
    for section in ("NAME", "SYNOPSIS", "DESCRIPTION", "FILES", "EXIT STATUS", "EXAMPLES"):
        if ".SH " + section not in manual.splitlines():
            raise ValueError(f"{page.name}: missing section {section}")
    flags = re.compile(r"--[a-z][a-z0-9-]*")
    options = set(flags.findall(help_text)) | {"--help"}
    for name, body in ((page.name, manual), (guide, text)):
        documented = set(flags.findall(body))
        if options - documented:
            raise ValueError(f"{name}: missing option {min(options - documented)}")
        if documented - options:
            raise ValueError(f"{name}: stale option {min(documented - options)}")
    return len(expected)


def headings(path):
    text = path.read_text(encoding="utf-8")
    for title in re.findall(r"^#{1,6} +(.+)$", text, re.MULTILINE):
        title = re.sub(r"\[([^\]]*)\]\([^)]+\)", r"\1", title)
        yield re.sub(r"[^\w -]", "", title.lower()).strip().replace(" ", "-")
    yield from re.findall(r'id="([^"]+)"', text)


def check_table(source, lines, number):
    """Require at least one complete row in the guides' pipe tables."""
    width = lines[number-1].count("|")

    def check_width(index):
        line = lines[index].rstrip()
        if not line.endswith("|") or line.replace(r"\|", "").count("|") != width:
            raise ValueError(f"{source}:{index+1}: inconsistent table width")

    if number == 1 or not lines[number-2].startswith("|"):
        raise ValueError(f"{source}:{number}: missing table header")
    check_width(number-2)
    if number >= len(lines) or not lines[number].startswith("|"):
        raise ValueError(f"{source}:{number}: empty table")
    index = number
    while index < len(lines) and lines[index].startswith("|"):
        check_width(index)
        index += 1


def local_links():
    files = list(ROOT.glob("*.md"))
    for directory in ("docs", "integration", "packaging"):
        files.extend((ROOT / directory).rglob("*.md"))
    anchors = {}
    count = 0
    for source in sorted(files):
        if not source.resolve().is_relative_to(ROOT):
            raise ValueError(f"guide outside checkout: {source.name}")
        fence = False
        lines = source.read_text(encoding="utf-8").splitlines()
        for number, line in enumerate(lines, 1):
            if line.lstrip().startswith("```"):
                fence = not fence
            if fence:
                continue
            if re.fullmatch(r"\|(?: *:?-+:? *\|)+", line.rstrip()):
                check_table(source.relative_to(ROOT), lines, number)
            for raw in re.findall(r"\]\(([^ )]+)\)", line):
                link = urlsplit(raw)
                if link.scheme in ("https", "http", "mailto"):
                    continue
                path = unquote(link.path)
                target = (source.parent / path).resolve() if path else source
                valid = (not link.scheme and not link.netloc and not Path(path).is_absolute()
                         and target.is_relative_to(ROOT) and target.is_file())
                if valid and link.fragment:
                    if target not in anchors:
                        anchors[target] = set(headings(target)) if target.suffix == ".md" else set()
                    valid = unquote(link.fragment) in anchors[target]
                if not valid:
                    raise ValueError(f"{source.relative_to(ROOT)}:{number}: broken local link {raw}")
                count += 1
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--desktop", action="store_true", help="check the independent adapter instead")
    args = parser.parse_args()
    command, guide = ("ae7-desktop", "integration/README.md") if args.desktop else ("ae7", "docs/commands.md")
    try:
        count = interface(command, guide)
        links = local_links()
    except (OSError, RuntimeError, ValueError) as error:
        print(f"check-docs: {error}", file=sys.stderr)
        return 1
    print(f"{command} signatures={count} links={links}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
