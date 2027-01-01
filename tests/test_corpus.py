"""Offline checks for published research records through the public CLI."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


TOOL = Path(__file__).resolve().parents[1] / "tools/corpus.py"


class Corpus(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.index = self.root / "docs/corpus"
        self.index.mkdir(parents=True)
        self.guide = self.root / "docs/audio/signal.md"
        self.guide.parent.mkdir()
        self.guide.write_text("# Basics\n\n## Digital peaks\n")
        (self.root / "README.md").write_text("# Fixture\n")
        self.source = dict(id="src-test", title="A test", authors="Example", year=None,
                           venue="Test", kind="report", url="https://example.org/test",
                           accessed="2027-01-01T02:00:00Z")
        self.record = dict(id="signal-peak", title="Sample peak", tags=["pcm", "levels"],
                           evidence="reported", claim="Signed samples", limit="No SPL.",
                           action="Compare at 250 Ω.", sources=["src-test"], paths=["README.md"],
                           guide="docs/audio/signal.md#digital-peaks")
        self.save("sources", self.source)
        self.save("signal", self.record)

    def save(self, name, *items):
        (self.index / f"{name}.jsonl").write_text(
            "".join(json.dumps(item, ensure_ascii=False) + "\n" for item in items), encoding="utf-8")

    def invoke(self, *args, error="", code=2):
        result = subprocess.run([sys.executable, "-B", TOOL, "--root", self.root, *args],
                                text=True, capture_output=True, timeout=4, cwd=self.root)
        self.assertEqual(result.returncode, code if error else 0, result.stderr)
        if error:
            self.assertIn(error, result.stderr)
            self.assertEqual(result.stdout, "")
            self.assertNotIn("Traceback", result.stderr)
        else:
            self.assertEqual(result.stderr, "")
        return result.stdout

    def test_index_queries_and_unicode_are_stable(self):
        extra = dict(self.record, id="signal-average", evidence="proposal", sources=[])
        self.save("signal", self.record, extra)
        self.assertEqual("topics=2 sources=1\n", self.invoke("check"))
        for item in (extra, self.record, self.source):
            self.assertEqual(json.loads(self.invoke("show", item["id"])), item)
        found = self.invoke("search", "PCM ω")
        self.assertEqual([json.loads(line) for line in found.splitlines()], [extra, self.record])
        self.assertEqual(json.loads(self.invoke("search", "src-test signed")), self.record)
        self.invoke("show", "missing", error="no matching record", code=1)
        self.invoke("search", "absent word", error="no matching record", code=1)
        self.invoke("search", " ", error="empty query")

    def test_invalid_lines_do_not_return_partial_matches(self):
        for tail, error in (("bad\n", "invalid JSON"), ("\n", "invalid JSON"),
                            ('{"id":"a","id":"b"}\n', "duplicate field"),
                            (json.dumps(self.record) + "\n", "duplicate record")):
            self.save("signal", self.record)
            with (self.index / "signal.jsonl").open("a") as output:
                output.write(tail)
            self.invoke("search", "peak", error="signal.jsonl:2: " + error)

    def test_no_missing_or_spurious_sources(self):
        for changes, message in ((dict(sources=["src-missing"]), "unknown source"),
                                 (dict(sources=[]), "source required"),
                                 (dict(evidence="corroborated"), "two sources"),
                                 (dict(sources=["src-test", "src-test"]), "duplicate sources"),
                                 (dict(evidence="support"), "invalid evidence"),
                                 (dict(evidence="proposal", sources=[]), "unused source")):
            self.save("signal", dict(self.record, **changes))
            self.invoke("check", error=message)

    def test_guide_and_project_targets(self):
        for path in ("../README.md", "/README.md", "absent.md"):
            self.save("signal", dict(self.record, paths=[path]))
            self.invoke("check", error="invalid project path")
        for location in ("README.md#basics", "docs/audio/signal.md", "docs/audio/signal.md#bad",
                         "docs/audio/lost.md#missing"):
            self.save("signal", dict(self.record, guide=location))
            self.invoke("check", error="invalid guide")

    def test_metadata_integrity(self):
        for changes, message in ((dict(year=False), "invalid year"), (dict(url="http://example.org"), "invalid URL"),
                                 (dict(accessed="2027-02-30T12:00:00Z"), "invalid UTC"),
                                 (dict(id="src test"), "invalid id"), (dict(venue=""), "invalid venue"),
                                 (dict(kind="marketing"), "invalid kind"), (dict(extra=True), "unexpected fields")):
            self.save("sources", dict(self.source, **changes))
            self.invoke("check", error=message)

    def test_missing_index_and_wrong_encoding(self):
        (self.index / "signal.jsonl").write_bytes(b"\xff")
        self.invoke("check", error="invalid UTF-8")
        (self.index / "sources.jsonl").unlink()
        self.invoke("check", error="missing sources.jsonl")
        self.invoke("--help")

    def test_topic_and_review_coverage(self):
        self.invoke("check", "--complete", error="missing topic files")
        for name in ("codecs", "dynamics", "listening", "restoration", "engineering", "reviews"):
            self.save(name, dict(self.record, id=name + "-overview"))
        self.invoke("check", "--complete", error="missing review tags")
        tags = ["aegis", "algorithms", "threading", "safety-runtime", "safety-release"]
        findings = [prefix + str(n + 1) for prefix, count in (("M", 6), ("C", 7), ("S", 6), ("F", 6))
                    for n in range(count)]
        reviews = [dict(self.record, id="reviews-" + label.lower(), tags=[label, "T01"])
                   for label in findings]
        reviews.append(dict(self.record, id="reviews-design", tags=tags))
        self.save("reviews", *reviews)
        self.invoke("check", "--complete", error="source absent from audio guides: src-test")
        (self.guide.parent / "README.md").write_text("[Read the report](https://example.org/test)\n")
        self.invoke("check", "--complete", error="missing task register")
        register = self.root / "docs/specs/tasks.md"
        register.parent.mkdir()
        row = "| T01 | R01 | D01 | Start | " + " ".join(findings) + " | Fixture |\n"
        register.write_text(row)
        self.assertEqual(self.invoke("check", "--complete"), f"topics={6 + len(reviews)} sources=1\n")
        register.write_text(row + row)
        self.invoke("check", "--complete", error="duplicate task T01")
        register.write_text(row.replace(" M1 ", " M9 "))
        self.invoke("check", "--complete", error="unknown finding M9")
        register.write_text(row)
        reviews[0]["tags"] = ["M1", "T02"]
        self.save("reviews", *reviews)
        self.invoke("check", "--complete", error="reviews-m1: task links disagree with register")

    def test_review_by_calendar_day_in_id_order(self):
        first = dict(self.source, id="src-first", accessed="2026-12-30T23:59:59Z")
        last = dict(self.source, id="src-third", accessed="2027-01-02T00:00:00Z")
        self.save("sources", last, self.source, first)
        self.save("signal", dict(self.record, sources=[last["id"], self.source["id"], first["id"]]))
        before = (self.index / "sources.jsonl").read_bytes()
        self.assertEqual("", self.invoke("review", "--as-of", "2027-01-02", "--days", "4"))
        rows = self.invoke("review", "--as-of", "2027-01-02", "--days", "1")
        self.assertEqual([json.loads(line) for line in rows.splitlines()], [first, self.source])
        self.assertEqual(before, (self.index / "sources.jsonl").read_bytes())

    def test_review_rejects_bad_date_or_window(self):
        for day in ("2027-02-29", "20270101", "2027-1-1"):
            self.invoke("review", "--as-of", day, "--days", "7", error="expected a date in YYYY-MM-DD")
        self.invoke("review", "--as-of", "2027-01-02", "--days", "0", error="days must be positive")


if __name__ == "__main__":
    unittest.main()
