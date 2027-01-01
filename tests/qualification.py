"""Find missing release evidence. Never authorizes publication or runs the artifact."""
import argparse
from datetime import date
import hashlib
import json
from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parents[1]
PLATFORMS = ("mint-22.3", "ubuntu-24.04")
ENVIRONMENTS = ("alsa-only", "desktop")
PROGRAMS = {"cli": "ae7", "desktop": "ae7-desktop"}
SHARED = {
    "native": ("metadata", "permission", "multiple-cards", "alternate-order", "cold-boot", "resume"),
    "package": ("install", "upgrade", "removal"),
    "release": ("qualification",),
}
CLI = {
    "levels": ("metadata",), "watch": ("metadata",),
    "mixer": ("restore", "busy"), "profiles": ("restore",),
    "stereo": ("configuration", "transfer"),
    "sb1521-3.5": ("transfer", "operator", "restore"),
    "analog-input": ("configuration", "transfer", "operator"),
    "duplex": ("configuration", "transfer"),
}
DESKTOP = {"adapter": ("absent", "disabled", "disconnected", "removed")}
ADDITIONAL = {
    "direct-jack": ("configuration", "transfer", "operator", "restore"),
    "sb1521-6.3": ("configuration", "transfer", "operator", "restore"),
    "sb1521-microphone": ("configuration", "transfer", "operator", "restore"),
    "line": ("configuration", "transfer", "operator"),
    "monitor": ("configuration", "transfer", "operator"),
    "duplex-latency": ("transfer", "measurement"),
    "headphone-response": ("measurement",),
    "processing": ("operator", "measurement", "restore"),
    "speakers-5.1": ("configuration", "transfer", "operator", "restore"),
    "optical-pcm": ("configuration", "transfer", "receiver", "restore"),
    "optical-ac3": ("configuration", "transfer", "receiver", "restore"),
    "optical-encoding": ("transfer", "receiver", "restore"),
    "mirror": ("transfer", "operator", "receiver", "restore"),
}
COORDS = ("platform", "kernel", "environment", "route", "test")
IDENTITY = ("component", "binary", "archive", *COORDS)
NOTES = ("endpoint", "settings", "method", "observation", "evidence")
FIELDS = {*IDENTITY, *NOTES, "date", "result"}
OTHER_ENVS = ("fixture", "socket-isolated", "disposable")
RESULTS = ("passed", "pending", "blocked", "rejected", "unsupported")


def unique(pairs):
    data = {}
    for key, value in pairs:
        if key in data:
            raise ValueError("duplicate JSON key")
        data[key] = value
    return data


def token(value):
    return isinstance(value, str) and re.fullmatch(r"[a-zA-Z0-9._+~-]{1,128}", value)


def sha(value):
    return isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value)


def validate(row, schema):
    if not isinstance(row, dict) or not FIELDS <= row.keys():
        raise ValueError("missing or unknown record fields")
    release = row["route"] == "release" and row["test"] == "qualification"
    if schema == 2 and release:
        claims = row.get("additional_routes")
        if (not isinstance(claims, list) or
                not all(isinstance(item, str) and item in ADDITIONAL for item in claims) or
                claims != sorted(set(claims)) or (claims and row["component"] != "cli")):
            raise ValueError("invalid or missing additional_routes")
    expected = FIELDS | {"additional_routes"} if schema == 2 and release else FIELDS
    if row.keys() != expected:
        raise ValueError("missing or unknown record fields")
    if not sha(row["binary"]):
        raise ValueError("invalid binary digest")
    if row["route"] in ("package", "release"):
        if not sha(row["archive"]):
            raise ValueError("invalid or missing archive digest")
    elif row["archive"] is not None:
        raise ValueError("archive applies only to package lifecycle and release records")
    for name, options in [("component", tuple(PROGRAMS)), ("environment", ENVIRONMENTS + OTHER_ENVS),
                          ("platform", PLATFORMS), ("result", RESULTS)]:
        if row[name] not in options:
            raise ValueError(f"invalid {name}")
    if not token(row["kernel"]):
        raise ValueError("invalid kernel")
    allowed = {**SHARED, **(CLI | ADDITIONAL if row["component"] == "cli" else DESKTOP)}
    route = row["route"]
    if not isinstance(route, str) or route not in allowed:
        raise ValueError("invalid route for component")
    tests = allowed[route]
    if route == "adapter":
        tests += ("enabled",)
    if row["test"] not in (*tests, "offline"):
        raise ValueError("invalid test for route")
    if row["test"] == "offline" and row["environment"] not in OTHER_ENVS:
        raise ValueError("offline test cannot fill a platform environment")
    try:
        observed = date.fromisoformat(row["date"])
    except (ValueError, TypeError) as exc:
        raise ValueError("invalid date") from exc
    if observed.isoformat() != row["date"]:
        raise ValueError("invalid date")
    for name in NOTES:
        value = row[name]
        if not isinstance(value, str) or not value.strip() or len(value) > 1024 or not value.isprintable():
            raise ValueError(f"invalid {name}")
    reference = row["evidence"]
    if not re.fullmatch(r"docs/(?:specs/)?[a-z0-9_-]+\.md#[a-z0-9_-]+", reference):
        raise ValueError("invalid evidence reference")
    doc, anchor = reference.split("#")
    page = ROOT / doc
    if not page.resolve().is_relative_to(ROOT / "docs") or not page.is_file():
        raise ValueError("missing evidence page")
    headings = re.findall(r"^#+ (.+)$", page.read_text(), re.MULTILINE)
    if not any(re.sub("[^a-z0-9 -]", "", h.lower()).replace(" ", "-") == anchor for h in headings):
        raise ValueError("missing evidence heading")


def load(path):
    if not path.is_file() or path.stat().st_size > 4 * 1024**2:
        raise ValueError("missing or oversized evidence file")
    return parse_records(path.read_bytes())


def parse_records(raw):
    """Apply the native schema to the same bytes a caller checked."""
    try:
        data = json.loads(raw, object_pairs_hook=unique)
    except (json.JSONDecodeError, UnicodeError, RecursionError) as exc:
        raise ValueError("invalid JSON") from exc
    if (not isinstance(data, dict) or set(data) != {"schema", "kernels", "records"} or
            type(data["schema"]) is not int or data["schema"] not in (1, 2) or
            not isinstance(data["kernels"], dict) or set(data["kernels"]) != set(PLATFORMS) or
            not isinstance(data["records"], list)):
        raise ValueError("invalid qualification schema")
    for kernel in data["kernels"].values():
        if kernel is not None and not token(kernel):
            raise ValueError("invalid target kernel")
    seen = set()
    for index, row in enumerate(data["records"], 1):
        try:
            validate(row, data["schema"])
        except ValueError as error:
            raise ValueError(f"record {index}: {error}") from error
        key = tuple(row[field] for field in IDENTITY)
        if key in seen:
            raise ValueError(f"duplicate evidence cell at record {index}")
        seen.add(key)
    return data


def digest(path):
    if not path.is_file() or not path.stat().st_size:
        raise ValueError("missing or empty artifact")
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def inventory(data, component, binary, archive, extra):
    # Scope travels with the artifact. Missing flags cannot silently omit
    # published claims. A broader comparison needs a fresh decision in
    # every real environment, even when its physical results were retained.
    declared = set(extra)
    for row in data["records"]:
        if (row["route"] == "release" and row["test"] == "qualification" and
                row["component"] == component and row["binary"] == binary and
                row["archive"] == archive and row["environment"] in ENVIRONMENTS):
            declared.update(row.get("additional_routes", []))
    routes = sorted(declared)
    scope = SHARED | (CLI if component == "cli" else DESKTOP)
    for route in routes:
        scope[route] = ADDITIONAL[route]
    expected = set()
    for system, kernel in data["kernels"].items():
        for environment in ENVIRONMENTS:
            for route, tests in scope.items():
                if route == "adapter" and environment == "desktop":
                    tests += ("enabled",)
                for test in tests:
                    expected.add((system, kernel, environment, route, test))
    passed, other = set(), []
    for index, row in enumerate(data["records"], 1):
        key = tuple(row[k] for k in COORDS)
        if (row["component"] == component and row["binary"] == binary and
                row["archive"] in (None, archive) and row["result"] == "passed" and key in expected and
                (row["route"] != "release" or row.get("additional_routes") == routes)):
            passed.add(key)
        else:
            other.append({"record": index, "result": row["result"], "environment": row["environment"]})

    def rows(keys):
        return [dict(zip(COORDS, key, strict=True)) for key in sorted(keys)]

    return {"component": component, "binary": binary, "archive": archive,
            "complete": passed == expected, "passed": rows(passed), "missing": rows(expected - passed),
            "additional_routes": routes, "other": other, "publication_authorized": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("component", choices=PROGRAMS)
    parser.add_argument("--records", type=Path, default=ROOT / "docs/specs/qualification.json")
    parser.add_argument("--binary", type=Path, help="select an exact executable by its SHA-256")
    parser.add_argument("--archive", type=Path, help="bind package lifecycle results to the exact archive")
    parser.add_argument("--include", choices=ADDITIONAL, action="append", default=[],
                        help="add a route to the scope already declared for this exact build and archive")
    parser.add_argument("--require", action="store_true", help="return 1 when any evidence is missing")
    parser.add_argument("--json", action="store_true", help="include every missing cell")
    args = parser.parse_args()
    if args.include and args.component != "cli":
        parser.error("additional physical routes apply to the native CLI")
    try:
        data = load(args.records)
        binary = digest(args.binary or ROOT / "build" / PROGRAMS[args.component])
        archive = digest(args.archive) if args.archive else None
        result = inventory(data, args.component, binary, archive, args.include)
    except (ValueError, OSError) as error:
        parser.error(str(error))
    if args.json:
        print(json.dumps(result, sort_keys=True))
    else:
        print(f"{args.component} executable {binary}")
        print("Additional routes: " + (", ".join(result["additional_routes"]) or "none"))
        for platform in PLATFORMS:
            kernel = data["kernels"][platform] or "kernel pending"
            for environment in ENVIRONMENTS:
                def count(group):
                    return sum(row["platform"] == platform and row["environment"] == environment
                               for row in result[group])
                print(f"{platform} {kernel} {environment} passed={count('passed')} missing={count('missing')}")
        print(f"Unmatched or nonpassing records {len(result['other'])}")
        print("Evidence complete" if result["complete"] else "Evidence incomplete. Use --json to list gaps.")
        print("Publication requires separate authorization.")
    return int(args.require and not result["complete"])


if __name__ == "__main__":
    sys.exit(main())
