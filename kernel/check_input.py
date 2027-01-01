# SPDX-License-Identifier: MIT
"""Check AE-7 Input Source metadata in an ae7 status report on stdin."""
import re
import sys


def main():
    key = "MIXER[0,0,0] Input Source = "
    rows = [line.removeprefix(key).rstrip() for line in sys.stdin if line.startswith(key)]
    if len(rows) != 1:
        print("expected one Input Source mixer control", file=sys.stderr)
        return 2
    match = re.fullmatch(r"(.+?)  ENUMERATED count=1 rw(?: locked)? \[([^\]]+)\]", rows[0])
    if not match or match[1] not in match[2].split(" | "):
        print("unexpected Input Source value or metadata", file=sys.stderr)
        return 2
    value, labels = match.groups()
    if labels != "Microphone | Line In":
        print(f"unexpected AE-7 Input Source choices [{labels}]", file=sys.stderr)
        return 1
    print(f"AE-7 Input Source = {value} [{labels}]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
