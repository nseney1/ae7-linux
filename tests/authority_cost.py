"""Compare two linked one-period test builds on the same dry material."""
import argparse
import json
import os
from pathlib import Path
import platform
import tempfile
import time

from authority import Authority
from authority_build import bound, fresh, guarded, interruptible
from build_receiver import build
from period import candidate
from quality_cost import TimedInvoke, build_messages, compare, sha, verify_stream


class DryCosts(TimedInvoke, Authority):
    fresh = False

    def pair(self, programs, runs, label, bits, frames, rate, case, error="", empty=False):
        self.prepare(bits, frames, rate)
        graph = self.plan.read_bytes()
        accepted = 0 if empty else frames
        payload = b"" if empty else self.expected
        # Each 129-frame source block takes 37,37,37,18 frames, except
        # for the tail. A single initial EAGAIN advances no sample.
        expected_calls = 0 if empty else 1 + (frames//129)*4 + (frames%129 + 36)//37

        def sample(side):
            self.binary = programs[side]
            self.fresh = self.guarded or (self.matched_terminal and side == "trial")
            result = self.transfer(case=case, error=error, profile=True)
            if self.matched_terminal:
                self.assertTrue(self.reviewed_graph)
                self.assertTrue(self.challenge.startswith("PLAY " if self.fresh else "APPLY"))
            else:
                self.assertEqual("Fixture only, linked-playback" in result.stdout, side == "trial")
            self.closed()
            self.assertEqual(self.operations, ["ro 9"] if case == "cancel-config" else ["ro 9", "rw 9"])
            self.assertEqual(self.source.read_bytes(), self.raw)
            self.assertEqual(self.plan.read_bytes(), graph)
            high, prep, loop, fixture, calls, polls, wakes = self.profile
            self.assertGreater(high, 0)
            self.assertEqual("write" in self.streams, not empty)
            if empty:
                self.assertEqual((prep, loop, fixture), (0, 0, 0))
            else:
                self.assertIn(f"program frames={frames}", self.streams)
                self.assertGreaterEqual(polls, calls)
                self.assertGreaterEqual(loop, fixture)
            verify_stream(self.payload, calls, payload, expected_calls)
            return dict(self.metrics, peak_kib=high, calls=calls, polls=polls, wakes=wakes,
                        prep_ns=prep, loop_ns=loop, sample_ns=fixture,
                        opens=sum(s.startswith("open ") for s in self.streams),
                        closes=sum(s.startswith("close ") for s in self.streams),
                        accepted=len(self.payload)//(4 if bits == 16 else 8))

        row = compare(runs, label, sample)
        return dict(row, frames=frames, bits=bits, rate=rate, period=43, buffer=129,
                    error=error, calls=expected_calls, accepted=accepted)

    def comparisons(self, programs, runs):
        rows = [self.pair(programs, runs, "one", 16, 1, 44100, "program"),
                self.pair(programs, runs, "tail", 24, 4097, 88200, "program")]
        for bits in (16, 24, 32):
            rows.append(self.pair(programs, runs, f"long{bits}", bits, 960000, 96000,
                                  "sbits-32" if bits == 32 else "program"))
        for case, reason in (("cancel-config", "canceled by signal 2"),
                             ("after-map-drop", "playback channel map changed after negotiation"),
                             ("period-ready", "canceled by signal 2"),
                             ("bad-close", "close PCM playback")):
            rows.append(self.pair(programs, runs, case, 24, 48000, 48000, case,
                                  reason, case != "bad-close"))
        return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=int, default=30)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--fresh", action="store_true", help="compare two bound builds with the same terminal setup")
    mode.add_argument("--guarded", action="store_true", help="check the permit during configured rereads")
    mode.add_argument("--retries", action="store_true", help="compare chunk checks with checks before file retries")
    args = parser.parse_args()
    runs = args.runs
    if not 2 <= runs <= 100 or runs % 2:
        parser.error("expected an even number of runs from 2 to 100")
    if not os.geteuid() or os.path.lexists("/dev/snd"):
        parser.error("requires an ordinary account without /dev/snd")
    with tempfile.TemporaryDirectory() as tmp:
        programs = {side: Path(tmp) / side for side in ("control", "trial")}
        with build_messages():
            control, trial = (bound, fresh) if args.fresh else (candidate, bound)
            if args.guarded:
                control, trial = fresh, guarded
            if args.retries:
                control, trial = guarded, interruptible
            build(programs["control"], overlay=control)
            build(programs["trial"], overlay=trial)
        p = DryCosts()
        try:
            p.setUp()
            p.guarded = args.guarded or args.retries
            p.matched_terminal = args.fresh or p.guarded
            report = dict(binary={k: sha(v) for k, v in programs.items()}, kernel=platform.release(), fresh=args.fresh,
                          machine=platform.machine(), cpus=len(os.sched_getaffinity(0)),
                          start=time.time(), load=os.getloadavg())
            if p.guarded:
                report["guarded"] = True
            if args.retries:
                report["retries"] = True
            report.update(rows=p.comparisons(programs, runs), end=time.time(), end_load=os.getloadavg())
            if args.retries:
                p.assertEqual(report["binary"], {k: sha(v) for k, v in programs.items()})
                for row in report["rows"]:
                    for pair in row["warmup"]+row["observations"]:
                        p.assertEqual(pair["control"]["polls"], pair["trial"]["polls"])
        finally:
            p.doCleanups()
    print(json.dumps(report, allow_nan=False))


if __name__ == "__main__":
    main()
