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

    def test_development_evidence_keeps_its_own_guide(self):
        plan = self.root / "docs/specs/audio-quality/research.md"
        plan.parent.mkdir(parents=True)
        plan.write_text("# Quality\n\n## Metering\n")
        link = "docs/specs/audio-quality/research.md#metering"
        self.save("quality", dict(self.record, id="quality-meter", guide=link))
        self.assertEqual(self.invoke("check"), "topics=2 sources=1\n")
        self.save("signal", dict(self.record, guide=link))
        self.invoke("check", error="signal.jsonl:1: invalid guide link")
        self.save("signal", self.record)
        self.save("quality", dict(self.record, id="quality-meter"))
        self.invoke("check", error="quality.jsonl:1: invalid guide link")

    def complete_index(self):
        for name in ("codecs", "dynamics", "listening", "restoration", "engineering"):
            self.save(name, dict(self.record, id=name + "-overview"))
        tags = ["aegis", "algorithms", "threading", "safety-runtime", "safety-release"]
        findings = [prefix + str(n + 1) for prefix, count in (("M", 6), ("C", 7), ("S", 6), ("F", 6))
                    for n in range(count)]
        self.reviews = [dict(self.record, id="reviews-" + label.lower(), tags=[label, "T01"])
                        for label in findings]
        self.reviews.append(dict(self.record, id="reviews-design", tags=tags))
        self.save("reviews", *self.reviews)
        self.citation = "[Read the report](https://example.org/test)\n"
        self.overview = self.guide.parent / "README.md"
        self.overview.write_text(self.citation)
        self.register = self.root / "docs/specs/tasks.md"
        self.register.parent.mkdir()
        self.row = "| T01 | R01 | D01 | Start | " + " ".join(findings) + " | Fixture |\n"
        self.register.write_text(self.row)
        self.plan = self.root / "docs/specs/audio-quality"
        self.plan.mkdir()
        (self.plan / "research.md").write_text("# Research\n" + self.citation)
        self.requirements = self.plan / "requirements.md"
        self.requirements.write_text("| QR01 | Read | One file |\n| QR02 | Analyze | Exact |\n")
        self.tasks = self.plan / "tasks.md"
        self.rows = "| Q01 | QR01 | Start | Reader | Cases |\n| Q02 | QR02 | Q01 | Meter | Count |\n"
        self.tasks.write_text(self.rows)
        self.quality = dict(self.record, id="quality-source", tags=["Q01", "Q02", "signal"],
                            guide="docs/specs/audio-quality/research.md#research")
        self.save("quality", self.quality)

    def test_topic_and_review_coverage(self):
        self.invoke("check", "--complete", error="missing topic files")
        self.complete_index()
        self.assertEqual(self.invoke("check", "--complete"), f"topics={7 + len(self.reviews)} sources=1\n")
        self.save("reviews", dict(self.record, id="reviews-overview"))
        self.invoke("check", "--complete", error="missing review tags")
        self.save("reviews", *self.reviews)
        self.register.unlink()
        self.invoke("check", "--complete", error="missing task register")
        self.register.write_text(self.row + self.row)
        self.invoke("check", "--complete", error="duplicate task T01")
        self.register.write_text(self.row.replace(" M1 ", " M9 "))
        self.invoke("check", "--complete", error="unknown finding M9")
        self.register.write_text(self.row)
        self.reviews[0]["tags"] = ["M1", "T02"]
        self.save("reviews", *self.reviews)
        self.invoke("check", "--complete", error="reviews-m1: task links disagree with register")

    def test_shared_citation_must_remain_in_both_guides(self):
        self.complete_index()
        (self.index / "quality.jsonl").unlink()
        self.invoke("check", "--complete", error="missing topic files: quality")
        self.save("quality", self.quality)
        self.overview.write_text("# Guide\n")
        self.invoke("check", "--complete", error="source absent from audio guides: src-test")
        self.overview.write_text(self.citation)
        (self.plan / "research.md").write_text("# Research\n")
        self.invoke("check", "--complete", error="source absent from quality guide: src-test")

    def test_each_guide_citation_needs_a_topic_in_that_collection(self):
        self.complete_index()
        extra = dict(self.source, id="src-quality", url="https://example.org/q")
        self.save("sources", self.source, extra)
        self.save("quality", dict(self.quality, sources=["src-quality"]))
        research = self.plan / "research.md"
        technical = "# Research\n[Technical](https://example.org/q)\n"
        research.write_text(technical)
        self.invoke("check", "--complete")
        for path, original, added, message in (
                (research, technical, self.citation, "quality guide: unindexed citation src-test"),
                (self.overview, self.citation, technical, "audio guides: unindexed citation src-quality"),
                (research, technical, "[New](https://example.org/new)\n", "quality guide: unregistered citation")):
            with self.subTest(message=message):
                path.write_text(original + added)
                self.invoke("check", "--complete", error=message)
                path.write_text(original)

    def test_quality_topics_match_tasks_and_requirements(self):
        self.complete_index()
        for tags, message in ((["Q02"], "unindexed quality task Q01"),
                              (["Q01", "Q02", "Q99"], "unknown quality task Q99"),
                              (["signal"], "quality-source: missing task tag")):
            with self.subTest(tags=tags):
                self.save("quality", dict(self.quality, tags=tags))
                self.invoke("check", "--complete", error=message)
        self.save("quality", self.quality)
        self.requirements.write_text("| QR01 | Read | One file |\n")
        self.invoke("check", "--complete", error="quality requirements disagree with task register")
        self.requirements.write_text("| QR01 | Read | One file |\n" * 2)
        self.invoke("check", "--complete", error="duplicate requirement QR01")
        self.requirements.unlink()
        self.invoke("check", "--complete", error="missing quality requirements")

    def test_quality_dependency_errors_are_reported(self):
        self.complete_index()
        for rows, error in ((self.rows + self.rows, "duplicate quality task Q01"),
                            (self.rows.replace("QR02", "QR01"), "Q02: expected QR02"),
                            (self.rows.replace("Start", "Q23"), "Q01: unknown prerequisite Q23"),
                            (self.rows.replace("Start", "Q02"), "quality task dependency cycle"),
                            (self.rows.replace("Start", ""), "Q01: missing prerequisites")):
            with self.subTest(error=error):
                self.tasks.write_text(rows)
                self.invoke("check", "--complete", error=error)
        self.tasks.unlink()
        self.invoke("check", "--complete", error="missing quality task register")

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
