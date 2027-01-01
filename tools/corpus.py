"""Validate and query the repository's audio research without a database or network."""
import argparse
from datetime import date, datetime
from graphlib import CycleError, TopologicalSorter
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit


SOURCE = {"id", "title", "authors", "year", "venue", "kind", "url", "accessed"}
TOPIC = {"id", "title", "tags", "evidence", "claim", "limit", "action", "sources", "paths", "guide"}
KINDS = {"standard", "documentation", "paper", "preprint", "report"}
EVIDENCE = {"standard", "corroborated", "reported", "research", "project", "proposal"}
QUALITY_GUIDE = "docs/specs/audio-quality/research.md"


def unique_fields(pairs):
    fields = {}
    for key, value in pairs:
        if key in fields:
            raise ValueError("duplicate field")
        fields[key] = value
    return fields


def text(value):
    return isinstance(value, str) and value.strip() and value.isprintable()


def source(record):
    year = record["year"]
    if year is not None and (type(year) is not int or not 1000 <= year <= 9999):
        raise ValueError("invalid year")
    if record["kind"] not in KINDS:
        raise ValueError("invalid kind")
    url = urlsplit(record["url"])
    if url.scheme != "https" or not url.hostname or url.username is not None or " " in record["url"]:
        raise ValueError("invalid URL")
    stamp = record["accessed"]
    try:
        parsed = datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        raise ValueError("invalid UTC timestamp") from None
    if parsed.strftime("%Y-%m-%dT%H:%M:%SZ") != stamp:
        raise ValueError("invalid UTC timestamp")


def local_file(root, name):
    path = Path(name)
    return (not path.is_absolute() and ".." not in path.parts and path.as_posix() == name
            and (root / path).resolve().is_relative_to(root) and (root / path).is_file())


def topic(record, root, registry):
    for key in ("tags", "sources", "paths"):
        values = record[key]
        if not isinstance(values, list) or not all(map(text, values)) or (key != "sources" and not values):
            raise ValueError(f"invalid {key}")
        if len(set(values)) != len(values):
            raise ValueError(f"duplicate {key}")
    evidence = record["evidence"]
    refs = record["sources"]
    if evidence not in EVIDENCE:
        raise ValueError("invalid evidence")
    if evidence not in ("project", "proposal") and not refs:
        raise ValueError("source required")
    if evidence == "corroborated" and len(refs) < 2:
        raise ValueError("corroborated topics require two sources")
    for ref in refs:
        if ref not in registry:
            raise ValueError(f"unknown source {ref}")
    if not all(local_file(root, name) for name in record["paths"]):
        raise ValueError("invalid project path")
    name, _, anchor = record["guide"].partition("#")
    guide_ok = (name == QUALITY_GUIDE if record["id"].startswith("quality-")
                else re.fullmatch(r"docs/audio/[A-Za-z0-9-]+\.md", name))
    if not guide_ok or not local_file(root, name) or not re.fullmatch("[a-z0-9-]+", anchor):
        raise ValueError("invalid guide link")
    guide = (root / name).read_text(encoding="utf-8")
    headings = re.findall(r"^#{1,6} +([A-Za-z0-9 -]+)$", guide, re.MULTILINE)
    if anchor not in {h.strip().lower().replace(" ", "-") for h in headings} and f'id="{anchor}"' not in guide:
        raise ValueError("invalid guide heading")


def load(root):
    folder = root / "docs/corpus"
    sources = folder / "sources.jsonl"
    if not sources.is_file():
        raise ValueError("missing sources.jsonl")
    registry = {}
    records = {}
    used = set()
    for path in [sources, *sorted(p for p in folder.glob("*.jsonl") if p != sources)]:
        if not path.is_file() or path.is_symlink() or not path.resolve().is_relative_to(root):
            raise ValueError(f"{path.name}: invalid index file")
        if not path.stat().st_size:
            raise ValueError(f"{path.name}: empty index")
        is_source = path == sources
        prefix = "src" if is_source else path.stem
        expected = SOURCE if is_source else TOPIC
        with path.open("rb") as stream:
            for number, line in enumerate(stream, 1):
                try:
                    item = json.loads(line.decode("utf-8"), object_pairs_hook=unique_fields)
                    if not isinstance(item, dict) or item.keys() != expected:
                        raise ValueError("unexpected fields")
                    for field in sorted(expected - {"year", "tags", "paths", "sources"}):
                        if not text(item[field]):
                            raise ValueError(f"invalid {field}")
                    key = item["id"]
                    if not re.fullmatch(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)+", key) or not key.startswith(prefix + "-"):
                        raise ValueError("invalid id")
                    if key in records:
                        raise ValueError(f"duplicate record {key}")
                    if is_source:
                        source(item)
                        registry[key] = item
                    else:
                        topic(item, root, registry)
                        used.update(item["sources"])
                    records[key] = item
                except UnicodeDecodeError:
                    raise ValueError(f"{path.name}:{number}: invalid UTF-8") from None
                except (json.JSONDecodeError, RecursionError):
                    raise ValueError(f"{path.name}:{number}: invalid JSON") from None
                except ValueError as error:
                    raise ValueError(f"{path.name}:{number}: {error}") from None
    unused = registry.keys() - used
    if unused:
        raise ValueError(f"unused source {min(unused)}")
    return records, len(registry)


def review_links(root, records, findings):
    register = "docs/specs/tasks.md"
    if not local_file(root, register):
        raise ValueError("missing task register")
    by_finding = {label: set() for label in findings}
    tasks = set()
    for line in (root / register).read_text(encoding="utf-8").splitlines():
        # The work register has task and requirement IDs in the first two
        # columns. Later tables also use task IDs, with prose in column two.
        if not re.match(r"^\|\s*T\d+\s*\|\s*R\d+\s*\|", line):
            continue
        cells = [part.strip() for part in line.strip("|").split("|", 5)]
        if len(cells) != 6:
            raise ValueError("invalid task register row")
        task = cells[0]
        if task in tasks:
            raise ValueError(f"duplicate task {task}")
        tasks.add(task)
        for label in cells[4].split():
            if label not in by_finding:
                raise ValueError(f"unknown finding {label}")
            by_finding[label].add(task)
    for label, expected in sorted(by_finding.items()):
        key = "reviews-" + label.lower()
        tags = records.get(key, {}).get("tags", [])
        linked = {tag for tag in tags if re.fullmatch(r"T\d+", tag)}
        if not expected or label not in tags or linked != expected:
            raise ValueError(f"{key}: task links disagree with register")


def quality_links(root, records):
    register = "docs/specs/audio-quality/tasks.md"
    requirements = "docs/specs/audio-quality/requirements.md"
    if not local_file(root, register):
        raise ValueError("missing quality task register")
    if not local_file(root, requirements):
        raise ValueError("missing quality requirements")

    # The work register starts with task, requirement and prerequisites.
    # Later tables give examples with the task ID followed by prose.
    graph = {}
    for line in (root / register).read_text(encoding="utf-8").splitlines():
        if not re.match(r"^\|\s*Q\d+\s*\|\s*QR\d+\s*\|", line):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|", 4)]
        if len(cells) != 5:
            raise ValueError("invalid quality task row")
        task, requirement, after = cells[:3]
        if task in graph:
            raise ValueError(f"duplicate quality task {task}")
        if requirement != "QR" + task[1:]:
            raise ValueError(f"{task}: expected QR{task[1:]}")
        if not after:
            raise ValueError(f"{task}: missing prerequisites")
        graph[task] = set() if after == "Start" else set(after.split())
    for task, parents in graph.items():
        unknown = parents - graph.keys()
        if unknown:
            raise ValueError(f"{task}: unknown prerequisite {min(unknown)}")
    try:
        TopologicalSorter(graph).prepare()
    except CycleError:
        raise ValueError("quality task dependency cycle") from None

    ids = set()
    for line in (root / requirements).read_text(encoding="utf-8").splitlines():
        match = re.match(r"^\|\s*(QR\d+)\s*\|", line)
        if match:
            if match[1] in ids:
                raise ValueError(f"duplicate requirement {match[1]}")
            ids.add(match[1])
    if not graph or ids != {"QR" + task[1:] for task in graph}:
        raise ValueError("quality requirements disagree with task register")

    indexed = set()
    for key, item in records.items():
        if not key.startswith("quality-"):
            continue
        tasks = {tag for tag in item["tags"] if re.fullmatch(r"Q\d+", tag)}
        if not tasks:
            raise ValueError(f"{key}: missing task tag")
        if tasks - graph.keys():
            raise ValueError(f"{key}: unknown quality task {min(tasks - graph.keys())}")
        indexed.update(tasks)
    if graph.keys() - indexed:
        raise ValueError(f"unindexed quality task {min(graph.keys() - indexed)}")


def guide_citations(records, topics, pages, label):
    sources = {ref for item in topics for ref in item["sources"]}
    documents = "\n".join(path.read_text(encoding="utf-8") for path in sorted(pages))
    linked = set(re.findall(r"\]\((https?://[^)\s]+)\)", documents))
    indexed = {records[ref]["url"] for ref in sources}
    for ref in sorted(sources):
        if records[ref]["url"] not in linked:
            raise ValueError(f"source absent from {label}: {ref}")
    for url in sorted(linked - indexed):
        for key, item in records.items():
            if item.get("url") == url:
                raise ValueError(f"{label}: unindexed citation {key}")
        raise ValueError(f"{label}: unregistered citation")


def require_coverage(root, records):
    subjects = {"signal", "codecs", "dynamics", "listening", "restoration", "engineering", "reviews"}
    if (root / "docs/specs/audio-quality").exists():
        subjects.add("quality")
    missing = subjects - {key.partition("-")[0] for key in records}
    if missing:
        raise ValueError("missing topic files: " + ", ".join(sorted(missing)))
    tags = {tag for key, item in records.items() if key.startswith("reviews-") for tag in item["tags"]}
    required = {"aegis", "algorithms", "threading", "safety-runtime", "safety-release"}
    findings = {f"{prefix}{i}" for prefix, count in (("M", 6), ("C", 7), ("S", 6), ("F", 6))
                for i in range(1, count + 1)}
    required.update(findings)
    if required - tags:
        raise ValueError("missing review tags: " + ", ".join(sorted(required - tags)))

    # A technical reference cannot replace a citation in the installed guide.
    user_topics = [item for key, item in records.items() if "guide" in item and not key.startswith("quality-")]
    guides = {root / item["guide"].partition("#")[0] for item in user_topics}
    if local_file(root, "docs/audio/README.md"):
        guides.add(root / "docs/audio/README.md")
    guide_citations(records, user_topics, guides, "audio guides")
    if "quality" in subjects:
        technical = [item for key, item in records.items() if key.startswith("quality-")]
        guide_citations(records, technical, [root / QUALITY_GUIDE], "quality guide")
    review_links(root, records, findings)
    if "quality" in subjects:
        quality_links(root, records)


def calendar_day(value):
    try:
        day = date.fromisoformat(value)
        if day.isoformat() == value:
            return day
    except ValueError:
        raise argparse.ArgumentTypeError("expected a date in YYYY-MM-DD") from None
    raise argparse.ArgumentTypeError("expected a date in YYYY-MM-DD")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1],
                        help="repository containing docs/corpus")
    commands = parser.add_subparsers(dest="operation", required=True)
    check = commands.add_parser("check", help="check all records and local links")
    check.add_argument("--complete", action="store_true", help="require every topic file and review group")
    review = commands.add_parser("review", help="list sources due for manual review as JSON Lines")
    review.add_argument("--as-of", required=True, type=calendar_day, metavar="YYYY-MM-DD", help="UTC date")
    review.add_argument("--days", required=True, type=int, help="minimum age in calendar days")
    commands.add_parser("show", help="print one JSON record by ID").add_argument("id")
    commands.add_parser("search", help="match all terms, output JSON Lines in ID order").add_argument("query", nargs="+")
    args = parser.parse_args()
    try:
        records, count = load(args.root.resolve())
        if args.operation == "check" and args.complete:
            require_coverage(args.root.resolve(), records)
    except (OSError, ValueError, RuntimeError) as error:
        parser.error(str(error))
    if args.operation == "check":
        print(f"topics={len(records) - count} sources={count}")
        return 0
    if args.operation == "review":
        if args.days <= 0:
            parser.error("days must be positive")
        matches = [key for key, item in sorted(records.items()) if "accessed" in item
                   and (args.as_of - date.fromisoformat(item["accessed"][:10])).days >= args.days]
    elif args.operation == "show":
        matches = [args.id] if args.id in records else []
    else:
        terms = " ".join(args.query).casefold().split()
        if not terms:
            parser.error("empty query")
        matches = []
        for key in sorted(records):
            body = json.dumps(list(records[key].values()), ensure_ascii=False).casefold()
            if all(term in body for term in terms):
                matches.append(key)
    if not matches and args.operation != "review":
        print("no matching record", file=sys.stderr)
        return 1
    for key in matches:
        print(json.dumps(records[key], ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
