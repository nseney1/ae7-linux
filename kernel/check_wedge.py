# SPDX-License-Identifier: MIT
"""Check Wedge Angle in an ae7 status report. This program only reads stdin."""
import argparse
import re
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fresh", action="store_true",
                        help="require the default before any mixer restore")
    args = parser.parse_args()
    key = "MIXER[0,0,0] Wedge Angle Capture Volume = "
    rows = [line.removeprefix(key).rstrip() for line in sys.stdin if line.startswith(key)]
    if len(rows) != 1:
        print("expected one Wedge Angle mixer control", file=sys.stderr)
        return 2
    match = re.fullmatch(r"(-?[0-9]{1,19})  INTEGER count=1 rw(?: locked)? "
                         r"range=20\.\.180 step=1(?: outside advertised range)?", rows[0])
    if not match:
        print("unexpected Wedge Angle value or metadata", file=sys.stderr)
        return 2
    value = int(match[1])
    if not 20 <= value <= 180:
        print(f"Wedge Angle {value} outside 20..180", file=sys.stderr)
        return 1
    if args.fresh and value != 30:
        print(f"expected initial Wedge Angle 30, got {value}", file=sys.stderr)
        return 1
    print(f"Wedge Angle {value} in range")
    return 0


if __name__ == "__main__":
    sys.exit(main())
