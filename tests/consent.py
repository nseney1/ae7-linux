"""One fresh response to a linked, generated dry trial. No host binaries."""
import os
import pty
import re
import select
import signal
import subprocess
import time

from cli import BUILD
from export import terminal as own_terminal


class Respond:
    fresh = True
    matched_terminal = False

    def invoke(self, args, env, answer, reviewed, terminal, umask):
        if not (self.fresh or self.matched_terminal) or not terminal or "--apply" not in args:
            return super().invoke(args, env, answer, reviewed, terminal, umask)
        self.challenge = None
        self.reviewed_graph = False
        master, slave = pty.openpty()
        try:
            with subprocess.Popen([self.binary, *args], cwd=BUILD, env=env, stdin=slave,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                  umask=umask, preexec_fn=own_terminal) as child:
                try:
                    out = b""
                    display = master if self.fresh else child.stdout
                    deadline = time.monotonic() + 5
                    while b"to confirm" not in out:
                        ready = select.select([display, child.stderr], [], [], max(0, deadline-time.monotonic()))[0]
                        self.assertTrue(ready, "timed out waiting for fixture review")
                        if display not in ready:
                            break
                        block = os.read(master if self.fresh else child.stdout.fileno(), 65536)
                        if not block:
                            break
                        out += block
                        self.assertLess(len(out), 65536)
                    if b"to confirm" in out:
                        pattern = rb"Type (PLAY [a-f0-9]{16}) to confirm" if self.fresh else rb"Type (APPLY) to confirm"
                        prompt = re.search(pattern, out)
                        self.assertIsNotNone(prompt)
                        self.reviewed_graph = b"Fixture only, linked-playback" in out
                        self.assertTrue(self.reviewed_graph)
                        self.assertEqual(self.log.read_text().splitlines(), ["ro 9"])
                        self.assertFalse(os.path.exists(env["AE7_PCM_LOG"]))
                        if reviewed:
                            reviewed()
                        self.challenge = prompt[1].decode()+"\n"
                        if answer == "signal":
                            child.send_signal(signal.SIGINT)
                        elif answer != "expire":
                            reply = self.challenge if answer == "fresh" else "\x04" if answer == "eof" else answer
                            os.write(master, reply.encode())
                    stdout, stderr = child.communicate(timeout=5)
                    if self.fresh and self.challenge:
                        self.assertFalse(self.challenge.strip().encode() in stdout+stderr)
                    captured = stdout if self.fresh else out+stdout
                    return subprocess.CompletedProcess(args, child.returncode, captured.decode(), stderr.decode())
                finally:
                    if child.poll() is None:
                        child.kill()
                        child.wait(timeout=2)
        finally:
            os.close(slave)
            os.close(master)
