"""Q16 generated dry plan against linked controls and PCM only."""
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

from build_receiver import build
from cli import Fixture
from authority_build import fresh, guarded, interruptible
from consent import Respond


def stimulus(bits, frames):
    low = -(1 << (bits - 1))
    fmt = "<hhhh" if bits == 16 else "<iiii"

    def pattern(factor):
        chunk = struct.pack(fmt, *(v*factor for v in (low, -low-1, -1, 0)))
        return (chunk*((frames+1)//2))[:frames*len(chunk)//2]

    return pattern(1), pattern(256 if bits == 24 else 1)


class Authority(Respond, Fixture):
    @classmethod
    def setUpClass(cls):
        if not os.geteuid() or os.path.lexists("/dev/snd"):
            raise RuntimeError("requires an ordinary account without /dev/snd")
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.binary = Path(temp.name) / "linked"
        cls.chunk = Path(temp.name) / "guarded"
        build(cls.binary, overlay=interruptible)
        build(cls.chunk, overlay=guarded)

    def setUp(self):
        super().setUp()
        self.card(9)
        self.source = self.root / "edited.raw"
        self.plan = self.root / "edited.raw.plan"
        self.prepare()

    def prepare(self, bits=24, frames=4097, rate=48000, period=43, buffer=129):
        fmt = {16: "S16_LE", 24: "S24_IN32_LE", 32: "S32_LE"}[bits]
        self.raw, self.expected = stimulus(bits, frames)
        self.source.write_bytes(self.raw)
        self.spec = dict(schema="ae7.render.fixture.v1", frames=frames, rate_hz=rate, format=fmt,
                         channels=["FL", "FR"], nodes=[dict(id="bypass", input="source")],
                         tail="aligned", destination="linked-playback")
        self.plan.write_text(json.dumps(self.spec)+"\n")
        self.args = ["pcm", "play", str(self.source), str(rate), fmt, str(frames),
                     "--period", str(period), "--buffer", str(buffer)]

    def transfer(self, case="program", *, error="", reviewed=None, answer=None,
                 apply=True, terminal=True, profile=False):
        if answer is None:
            answer = "fresh" if self.fresh else "APPLY\n"
        with tempfile.TemporaryDirectory(dir=self.root) as tmp:
            return self._transfer(Path(tmp), case, error, reviewed, answer, apply, terminal, profile)

    def _transfer(self, run, case, error, reviewed, answer, apply, terminal, profile):
        self.log.write_text("")
        log, accepted = run / "streams", run / "accepted"
        env = dict(AE7_ROOT=str(self.root), AE7_LOG=str(self.log), AE7_EXPANDED="1", AE7_FIXTURE_DRY="1",
                   AE7_CASE=case, AE7_PCM_LOG=str(log), AE7_BYTES=str(accepted),
                   ALSA_CONFIG_PATH="/no/system/config")
        if profile:
            env["AE7_PROFILE"] = str(run / "memory")
        if case == "after-recheck":
            env.update(LD_PRELOAD=str(self.probe), AE7_CHECK_BODY=str(self.source),
                       AE7_CHECK_PLAN=str(self.plan), AE7_CHECK_AT=str(self.check_at),
                       AE7_CHECK_OFFSET=str(self.split_offset), AE7_CHECK_EINTR=str(self.interruptions),
                       AE7_CHECK_FAULT=self.fault)
            if self.check_cancel:
                env["AE7_CHECK_CANCEL"] = "1"
            if self.split_read:
                env["AE7_CHECK_SPLIT"] = self.split_read
            if self.check_event:
                env["AE7_CHECK_EVENT"] = "1"
        result = self.invoke(self.args + (["--apply"] if apply else []), env, answer, reviewed, terminal, -1)
        if profile:
            self.profile = tuple(map(int, (run / "memory").read_text().split()))
        self.streams = log.read_text().splitlines() if log.exists() else []
        self.payload = accepted.read_bytes() if accepted.exists() else b""
        self.operations = self.log.read_text().splitlines()
        self.assertEqual(result.returncode, int(bool(error)), result.stderr)
        if error:
            self.assertIn(error, result.stderr)
        else:
            self.assertEqual(result.stderr, "")
        self.assertFalse(any(x.startswith("write ") for x in self.operations))
        return result

    def no_open(self):
        self.assertEqual(self.streams, [])
        self.assertEqual(self.payload, b"")
        self.assertNotIn("rw 9", self.operations)

    def closed(self):
        self.assertEqual([s for s in self.streams if s.startswith("open ")], ["open 9 0 playback"])
        self.assertEqual([s for s in self.streams if s.startswith("close ")], ["close playback"])
        self.assertEqual(self.streams[-1], "close playback")

    def test_confirmed_identity_and_empty_plans(self):
        for bits in (16, 24, 32):
            for rate in (44100, 48000, 88200, 96000):
                self.prepare(bits=bits, rate=rate)
                kind = "bypass"
                if rate in (44100, 88200):
                    self.spec["nodes"] = []
                    self.plan.write_text(json.dumps(self.spec))
                    kind = "empty"
                result = self.transfer(case="sbits-32" if bits == 32 else "period-short")
                self.assertIn(f"linked-playback, {kind}, aligned, FL,FR, {bits} bits, no gain", result.stdout)
                self.assertIn(f"significant bits={bits}", result.stdout)
                self.assertIn("effective precision=unmeasured", result.stdout)
                self.assertIn("playback frames=4097 (physical mapping unverified)", result.stdout)
                self.assertEqual(self.source.read_bytes(), self.raw)
                self.assertEqual(self.payload, self.expected)
                self.assertEqual(self.operations, ["ro 9", "rw 9"])
                self.closed()
                if bits != 32:
                    calls = [tuple(map(int, s.split()[2:])) for s in self.streams if s.startswith("io ")]
                    self.assertEqual(calls[0], (43, -11))
                    self.assertTrue(all(0 < req <= 43 and 0 < n <= req for req, n in calls[1:]))
                    self.assertEqual(sum(n for _, n in calls[1:]), 4097)

    def enable_probe(self):
        self.split_read, self.split_offset = "", 0
        self.interruptions, self.fault = 0, ""
        self.check_event, self.check_cancel, self.check_at = False, False, 0
        self.probe = self.root / "recheck.so"
        subprocess.run(["clang-19", "-std=gnu11", "-Wall", "-Wextra", "-Werror", "-fPIC", "-shared",
                        Path(__file__).with_name("recheck_io.c"), "-o", self.probe], check=True, timeout=30)

    def check_reads(self, reads, error=""):
        plan = self.plan.read_bytes()
        result = self.transfer("after-recheck", error=error)
        self.closed()
        if error:
            self.assertIn("(playback=0 capture=0)", result.stderr)
            self.assertEqual(self.payload, b"")
            self.assertEqual([s for s in self.streams if s.startswith("drop ")], ["drop playback frames=0"])
            self.assertEqual(self.streams[-2], "drop playback frames=0")
            self.assertFalse(any(s.startswith(("io ", "drain", "write")) for s in self.streams))
        else:
            self.assertEqual(self.payload, self.expected)
        self.assertEqual([op for op in self.operations if op.startswith("read ")], reads)
        self.assertEqual(self.source.read_bytes(), self.raw)
        self.assertEqual(self.plan.read_bytes(), plan)

    def split_cases(self):
        reads = [("source", 0, 32768), ("source", 32768, 8), ("plan", 0, self.plan.stat().st_size)]
        full = [f"read {name} {offset} {size}" for name, offset, size in reads]
        for i, (self.split_read, self.split_offset, length) in enumerate(reads):
            head = f"read {self.split_read} {self.split_offset}"
            tail = f"read {self.split_read} {self.split_offset+3}"
            yield full[:i], head, tail, length-3, full[i+1:]

    def test_split_reread(self):
        self.enable_probe()
        trial = self.binary
        for self.binary in (trial, self.chunk):
            for before, head, tail, left, rest in self.split_cases():
                for self.interruptions in (0, 1):
                    self.check_at = len(before)+1
                    for trigger, error in (("expire", "fixture permission expired"),
                                           ("signal", "canceled by signal 2"),
                                           ("mixer", "mixer event invalidated transfer")):
                        with self.subTest(trial=self.binary == trial, part=head, trigger=trigger,
                                          interrupted=self.interruptions):
                            self.check_cancel = trigger == "signal"
                            self.check_event = trigger == "mixer"
                            reads = [head+" -4"]*self.interruptions + [head+" 3", tail+f" {left}"]
                            self.check_reads(before + (reads[:1] if self.binary == trial else reads), error)

    def test_progress_after_short_returns(self):
        self.enable_probe()
        trial = self.binary
        for self.binary in (trial, self.chunk):
            for before, head, tail, left, rest in self.split_cases():
                for self.interruptions in (0, 1, 8):
                    with self.subTest(trial=self.binary == trial, part=head, interrupted=self.interruptions):
                        self.check_reads(before + [head+" -4"]*self.interruptions
                                         + [head+" 3", tail+f" {left}", *rest])

    def test_retry_read_errors(self):
        self.enable_probe()
        for before, head, tail, left, _ in self.split_cases():
            for self.fault, n, message in (("eof", 0, "Unexpected end of file"),
                                           ("io", -5, "Input/output error"),
                                           ("change", left, "file changed")):
                with self.subTest(part=head, fault=self.fault):
                    self.interruptions = 0
                    self.check_reads(before + [head+" 3", tail+f" {n}"],
                                     "stale fixture plan" if self.split_read == "plan" else message)
            self.interruptions, self.fault = 9, ""
            self.check_reads(before + [head+" -4"]*9,
                             "stale fixture plan" if self.split_read == "plan" else "Interrupted system call")

    def test_expiry_during_reread(self):
        self.enable_probe()
        control = self.root / "prior"
        build(control, overlay=fresh)
        trial = self.binary
        for self.binary in (control, self.chunk, trial):
            for bits, stride in ((16, 4), (24, 8)):
                for frames in (1, 4096, 4097, 8193):
                    self.prepare(bits, frames)
                    plan = self.plan.read_bytes()
                    reads = [f"read source {i*stride} {min(frames-i, 4096)*stride}"
                             for i in range(0, frames, 4096)] + [f"read plan 0 {len(plan)}"]
                    self.check_at, self.check_cancel = 0, False
                    self.transfer("after-recheck")
                    self.closed()
                    self.assertEqual(self.payload, self.expected)
                    self.assertEqual([op for op in self.operations if op.startswith("read ")], reads)
                    for self.check_at in range(1, len(reads)+1):
                        for self.check_cancel, error in ((False, "fixture permission expired"),
                                                         (True, "canceled by signal 2")):
                            with self.subTest(guard=self.binary == trial, bits=bits, frames=frames,
                                              at=self.check_at, cancel=self.check_cancel):
                                result = self.transfer("after-recheck", error=error)
                                self.assertIn("(playback=0 capture=0)", result.stderr)
                                self.assertEqual(self.payload, b"")
                                self.assertEqual([s for s in self.streams if s.startswith("drop ")],
                                                 ["drop playback frames=0"])
                                self.assertEqual(self.streams[-2], "drop playback frames=0")
                                self.assertFalse(any(s.startswith(("io ", "drain", "write")) for s in self.streams))
                                self.closed()
                                # The prior reader checked SIGINT between source chunks,
                                # but checked neither guard before the following plan.
                                stops = self.binary != control or (self.check_cancel and self.check_at < len(reads)-1)
                                self.assertEqual([op for op in self.operations if op.startswith("read ")],
                                                 reads[:self.check_at] if stops else reads)
                                self.assertEqual(self.source.read_bytes(), self.raw)
                                self.assertEqual(self.plan.read_bytes(), plan)

    def test_after_configuration_with_no_metadata_change(self):
        # Final graph whitespace or one low bit in the last sample changes
        # in pread only. Neither the graph semantics nor the peak change.
        for case, message in (("after-graph", "stale fixture plan"), ("after-body", "fixture recheck: file changed")):
            original = self.plan.read_bytes()
            result = self.transfer(case, error=message)
            self.assertIn("playback=0 capture=0", result.stderr)
            self.assertEqual(self.source.read_bytes(), self.raw)
            self.assertEqual(self.plan.read_bytes(), original)
            self.assertNotIn("write", self.streams)
            self.assertEqual(self.payload, b"")
            self.closed()

    def test_invalid_before_review(self):
        for patch, reason in ((dict(rate_hz=44100), "fixture plan mismatch"),
                              (dict(frames=4096), "fixture plan mismatch"),
                              (dict(format="S32_LE"), "fixture plan mismatch"),
                              (dict(nodes=[dict(id="gain", input="source")]), "unsupported graph"),
                              (dict(destination="memory"), "invalid plan"),
                              (dict(channels=["FR", "FL"]), "invalid plan"),
                              (dict(secret="private-canary"), "invalid plan")):
            self.plan.write_text(json.dumps(dict(self.spec, **patch)))
            result = self.transfer(error=reason)
            self.assertEqual(result.stdout, "")
            self.assertNotIn("private-canary", result.stderr)
            self.no_open()
        for invalid, reason in ((b"", "invalid fixture plan file"), (bytes(1025), "invalid fixture plan file"),
                                (b"\xff", "invalid fixture plan text"),
                                (b'{"schema":"x",'+json.dumps(self.spec).encode()[1:], "invalid plan")):
            self.plan.write_bytes(invalid)
            self.transfer(error=reason)
            self.no_open()
        target = self.plan.rename(self.root / "elsewhere")
        self.transfer(error="cannot read fixture plan")
        self.no_open()
        self.plan.symlink_to(target)
        self.transfer(error="invalid fixture plan file")
        self.no_open()

    def test_review_is_not_permission(self):
        result = self.transfer(apply=False)
        self.assertIn("Preview (no PCM open)", result.stdout)
        self.assertIn("Fixture only, linked-playback", result.stdout)
        self.no_open()
        self.transfer(answer="no\n", error="canceled")
        self.no_open()
        self.transfer(terminal=False, error="confirmation requires a terminal")
        self.no_open()
        for option in ("--expect", "--save-review"):
            self.args[-2:] = [option, str(self.plan)]
            self.transfer(apply=option == "--expect", error="usage:")
            self.no_open()

    def test_not_reusable(self):
        self.transfer(answer="APPLY\n", error="canceled")
        self.no_open()
        first = self.challenge
        self.transfer(answer=first, error="canceled")
        self.no_open()
        self.assertTrue(self.challenge != first)
        self.transfer()
        self.assertEqual(self.payload, self.expected)

    def test_challenge_stays_on_terminal(self):
        for answer, reason in (("no\n", "canceled"), ("fresh", "")):
            result = self.transfer(answer=answer, error=reason)
            self.assertTrue(self.challenge and self.challenge.startswith("PLAY "))
            self.assertFalse(self.challenge.strip() in result.stdout + result.stderr)
            if reason:
                self.no_open()

    def test_bounded_consent(self):
        for answer, err in (("eof", "canceled"), ("signal", "canceled by signal 2"),
                            ("expire", "fixture review expired")):
            with self.subTest(answer=answer):
                self.transfer(answer=answer, error=err)
                self.no_open()

    def test_authority_expiry(self):
        for case, accepted in (("review", 0), ("config", 0), ("ready", 0),
                               ("write", 43), ("drain", 4097)):
            with self.subTest(case=case):
                label = "fixture review expired" if case == "review" else "fixture permission expired"
                result = self.transfer("period-expire-"+case, error=label)
                self.assertEqual(self.payload, self.expected[:accepted*8])
                if case == "review":
                    self.no_open()
                    continue
                self.closed()
                self.assertFalse(any(s.startswith("program frames=") for s in self.streams))
                if case != "config":
                    self.assertIn(f"(playback={accepted} capture=0)", result.stderr)
                    self.assertEqual(self.streams[-2], f"drop playback frames={accepted}")
                calls = [s for s in self.streams if s.startswith("io ")]
                self.assertEqual(len(calls), (accepted+42)//43)

    def test_same_bytes_new_inode(self):
        def replace():
            self.plan.rename(self.root / "prior")
            self.plan.write_bytes((self.root / "prior").read_bytes())

        self.transfer(reviewed=replace, error="stale fixture plan")
        self.no_open()

    def test_preflight_refuses_route_map_or_precision_change(self):
        for case, message in (
                ("cancel-config", "canceled by signal 2"), ("dry-no-map", "fixture requires FL,FR"),
                ("drift", "PCM parameter readback mismatch"), ("buffer-drift", "PCM period or buffer readback mismatch"),
                ("swapped-map", "unexpected PCM channel map"), ("sub-24", "fixture precision mismatch"),
                ("sbits-unknown", "fixture precision mismatch"), ("sbits-32", "fixture precision mismatch"),
                ("after-map-swap", "playback channel map changed after negotiation"),
                ("after-map-drop", "playback channel map changed after negotiation"),
                ("after-level", "conflict on Front Playback Volume"), ("after-output", "conflict on Output Select")):
            with self.subTest(case=case):
                self.transfer(case, error=message)
                self.assertNotIn("write", self.streams)
                self.assertEqual(self.payload, b"")
                self.closed()
        self.prepare(bits=32)
        self.transfer(error="fixture precision mismatch")
        self.assertEqual(self.payload, b"")
        self.closed()

    def test_revocation_positions_and_queue_bounds(self):
        for case, accepted in (("ready", 0), ("empty", 0), ("write", 43), ("partial", 37),
                               ("guard", 43), ("queued", 172), ("queued-guard", 172),
                               ("final", 48000), ("drain", 48000)):
            with self.subTest(case=case):
                self.prepare(frames=48000)
                reason = "mixer event invalidated transfer" if "guard" in case else "canceled by signal 2"
                result = self.transfer("period-"+case, error=reason)
                self.assertIn(f"(playback={accepted} capture=0)\n"
                              f"possible ring frames before stop playback=0..{min(accepted,129)} "
                              "capture=0..0 capacity=129\n"
                              "revocation can race one request of up to 43 frames, downstream delay unknown",
                              result.stderr)
                self.assertEqual(self.payload, self.expected[:8*accepted])
                calls = [tuple(map(int, s.split()[2:])) for s in self.streams if s.startswith("io ")]
                self.assertTrue(all(0 < req <= 43 and (n == -11 or 0 <= n <= req) for req, n in calls))
                self.assertEqual(sum(max(n, 0) for _, n in calls), accepted)
                count = (accepted+42)//43 + int(case in ("partial", "empty"))
                self.assertEqual(len(calls), count)
                self.assertEqual("program frames=48000" in self.streams, case == "drain")
                self.assertEqual(self.streams[-2], f"drop playback frames={accepted}")
                self.closed()

    def test_no_replay_or_masked_recovery(self):
        for case, error in (("lost", "playback disconnected"), ("xrun", "playback XRUN (-32) XRUNs=1"),
                            ("suspend", "playback suspended"), ("stall", "PCM playback timeout")):
            with self.subTest(case=case):
                result = self.transfer(case, error=error)
                self.assertIn("(playback=0 capture=0)", result.stderr)
                self.assertEqual(self.payload, b"")
                self.closed()
        self.transfer("bad-close", error="close PCM playback")
        self.assertEqual(self.payload, self.expected)
        self.closed()
        result = self.transfer("period-cleanup", error="canceled by signal 2")
        failures = ["(playback=43 capture=0)", "drop playback", "close PCM playback", "close writable control"]
        offsets = [result.stderr.index(text) for text in failures]
        self.assertEqual(offsets, sorted(offsets))
        self.assertEqual(self.payload, self.expected[:43*8])
        self.assertEqual(self.streams[-2], "drop playback frames=43")
        self.closed()

    def test_replaced_source(self):
        self.transfer(reviewed=lambda: self.source.write_bytes(self.raw[:-1]+b"\1"), error="stale PCM source")
        self.no_open()

    def test_changed_graph_stops_before_open(self):
        def edit():
            self.spec["nodes"] = []
            self.plan.write_text(json.dumps(self.spec))

        self.transfer(reviewed=edit, error="stale fixture plan")
        self.assertEqual(self.operations, ["ro 9"])
        self.assertEqual(self.streams, [])
        self.assertEqual(self.payload, b"")


class Costs(unittest.TestCase):
    def test_dry_comparison(self):
        self.comparison(False)

    def test_challenge_comparison(self):
        self.comparison(True)

    def test_guard_comparison(self):
        self.comparison(False, guarded=True)

    def test_retry_comparison(self):
        self.comparison(False, guarded=True, retries=True)

    def comparison(self, fresh, guarded=False, retries=False):
        options = ["--retries"] if retries else ["--guarded"] if guarded else ["--fresh"] if fresh else []
        result = subprocess.run([sys.executable, "-B", Path(__file__).with_name("authority_cost.py"),
                                 "--runs", "2", *options], capture_output=True, timeout=360)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn(b"/tmp/", result.stdout)
        self.assertNotIn(b"PLAY ", result.stdout+result.stderr)
        self.assertNotIn(str(Path.home()).encode(), result.stdout)
        data = json.loads(result.stdout)
        self.assertIs(data["fresh"], fresh)
        if guarded:
            self.assertIs(data["guarded"], True)
        if retries:
            self.assertIs(data["retries"], True)
        self.assertNotEqual(data["binary"]["control"], data["binary"]["trial"])
        cases = {"one", "tail", "long16", "long24", "long32", "cancel-config",
                 "after-map-drop", "period-ready", "bad-close"}
        for row in data["rows"]:
            cases.remove(row["case"])
            self.assertEqual(len(row["warmup"]), 2)
            self.assertEqual(len(row["observations"]), 2)
            for i, pair in enumerate(row["observations"]):
                self.assertEqual(list(pair), ["control", "trial"][::(-1)**i])
                if retries:
                    # With unforced complete file reads the extra checks
                    # must leave the ordinary guard schedule unchanged.
                    self.assertEqual(pair["control"]["polls"], pair["trial"]["polls"])
                for obs in pair.values():
                    self.assertGreater(obs["peak_kib"], 0)
                    self.assertEqual(obs["accepted"], row["accepted"])
                    self.assertEqual(obs["calls"], row["calls"])
                    self.assertEqual(obs["opens"], 1)
                    self.assertEqual(obs["closes"], 1)
            empty = row["case"] in ("cancel-config", "after-map-drop", "period-ready")
            self.assertEqual(row["accepted"], 0 if empty else row["frames"])
            self.assertEqual(row["calls"] == 0, empty)
        self.assertFalse(cases)


if __name__ == "__main__":
    unittest.main()
