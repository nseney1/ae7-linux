"""Public, read-only adapter behavior with a second card and a private graph."""
import copy
import json
import subprocess
import unittest

from cli import BUILD, Fixture


def object_row(kind, ident, **info):
    return {"id": ident, "type": "PipeWire:Interface:" + kind, "info": info}


def graph(n=9):
    props = {"media.class": "Audio/Device", "device.api": "alsa",
             "device.bus-path": f"pci-0000:{n:02x}:00.0", "api.alsa.card": n,
             "alsa.card": n, "api.alsa.path": f"hw:{n}", "api.alsa.use-acp": True,
             "device.vendor.id": "0x1102", "device.product.id": "0x0010"}
    active = {"Profile": [{"name": "output:analog-stereo+input:analog-stereo"}],
              "Route": [{"name": "analog-input-linein", "direction": "Input",
                         "device": 0, "available": "yes"},
                        {"name": "analog-output-lineout;output-speaker", "direction": "Output",
                         "device": 5, "available": "unknown"}]}
    node = {"device.id": 73, "device.api": "alsa", "alsa.card": n, "alsa.device": 0,
            "audio.channels": 2}
    return [
        object_row("Device", 73, props=props, params=active),
        object_row("Node", 91, props={**node, "media.class": "Audio/Source", "card.profile.device": 0}),
        object_row("Node", 94, props={**node, "media.class": "Audio/Sink", "card.profile.device": 5}),
        object_row("Node", 17, props={"media.class": "Stream/Output/Audio",
                                      "application.name": "private player"}),
        object_row("Link", 84, **{"state": "active", "output-node-id": 17, "input-node-id": 94}),
        object_row("Link", 85, **{"state": "paused", "output-node-id": 17, "input-node-id": 94}),
        object_row("Device", 12, props={**props, "device.bus-path": "pci-0000:01:00.0",
                                         "alsa.card": 1, "api.alsa.card": 1, "api.alsa.path": "hw:1"},
                   params={"Profile": [{"name": "other-card-profile"}]}),
        {"id": 64, "type": "PipeWire:Interface:Metadata",
         "metadata": [{"key": "default.audio.sink", "value": {"name": "other-card-sink"}}]},
    ]


class Desktop(Fixture):
    binary = "./ae7-desktop"

    def setUp(self):
        super().setUp()
        self.card(1, pci="1102:0061")
        self.card(9)

    def compare(self, data, **kwargs):
        return self.cli("--compare", answer=json.dumps(data), **kwargs)

    def test_device_routes_and_direct_application_links(self):
        out = self.compare(graph())
        self.assertEqual(self.operations, ["ro 9"])
        self.assertIn("AE-7 hw:9 pci-0000:09:00.0 PipeWire device=73 ACP=true UCM=unknown", out)
        self.assertIn("Profile output:analog-stereo+input:analog-stereo", out)
        self.assertIn("Input analog-input-linein available=yes ALSA=Microphone labels=differ", out)
        self.assertIn("Output analog-output-lineout;output-speaker available=unknown "
                      "ALSA=Speakers labels=unknown", out)
        self.assertIn("Audio/Sink node=94 hw:9,0 channels=2 active-stream-links=1", out)
        self.assertIn("Audio/Source node=91 hw:9,0 channels=2 active-stream-links=0", out)
        self.assertNotIn("private", out)
        self.assertNotIn("other-card", out)
        self.assertIn("auto-detect=on", out)

    def test_disabled_by_default_and_independent_from_native(self):
        self.assertIn("usage: ae7-desktop --compare", self.cli("--help"))
        self.assertEqual(self.operations, [])
        self.cli("status", error="usage: ae7-desktop --compare")
        self.assertEqual(self.operations, [])
        version = subprocess.check_output(["./ae7", "--version"], cwd=BUILD, timeout=2, text=True)
        self.assertEqual(self.cli("--version"), version)
        self.assertEqual(self.operations, [])
        self.binary = "./ae7"
        before = self.cli("status")
        self.binary = "./ae7-desktop"
        self.cli("--compare", answer="", error="desktop snapshot missing")
        self.assertEqual(self.operations, [])
        self.compare(graph(), case="rec-line")
        self.binary = "./ae7"
        self.assertEqual(before, self.cli("status"))

    def test_reordering_and_textual_numbers(self):
        for folder in (self.sound / "card9", self.hda / "hdaudioC9D3"):
            folder.rename(folder.with_name("unplugged"))
        self.card(16)
        data = graph(16)
        data[0]["info"]["props"].update({"api.alsa.card": "16", "api.alsa.use-ucm": False})
        data[1]["info"]["props"].update({"device.id": "73", "alsa.device": "0"})
        out = self.compare(data[::-1], case="rec-line")
        self.assertIn("ALSA=Line In labels=agree", out)
        self.assertIn("ACP=true UCM=false", out)
        self.assertEqual(self.operations, ["ro 16"])

    def test_missing_ambiguous_or_stale_device(self):
        self.compare(graph()[1:], error="AE-7 absent from desktop snapshot")
        duplicate = copy.deepcopy(graph()[0])
        duplicate["id"] = 60
        self.compare(graph() + [duplicate], error="ambiguous desktop AE-7")
        for name, wrong in (("alsa.card", 1), ("api.alsa.card", "09"), ("device.product.id", "0x0099"),
                            ("api.alsa.path", "hw:1"), ("device.api", "other")):
            with self.subTest(name=name):
                data = graph()
                data[0]["info"]["props"][name] = wrong
                self.compare(data, error="desktop device identity mismatch")
                self.assertEqual(self.operations, [])
        self.card(11)
        self.compare(graph(), error="ambiguous AE-7 (multiple cards)")

    def test_stale_nodes_routes_and_unknown_ports(self):
        data = graph()
        data[1]["info"]["props"]["alsa.card"] = 1
        self.compare(data, error="desktop node identity mismatch")
        data = graph()
        data[1]["info"]["props"]["alsa.device"] = 1
        self.compare(data, error="desktop node has no matching ALSA endpoint")
        data = graph()
        data[0]["info"]["params"]["Route"][0]["device"] = 3
        out = self.compare(data)
        self.assertIn("Input analog-input-linein available=yes ALSA=Microphone labels=unknown", out)
        data = graph()
        data[0]["info"]["params"]["Route"][0]["name"] = "analog-input-mic-extra"
        self.assertIn("ALSA=Microphone labels=unknown", self.compare(data))
        params = data[0]["info"]["params"]
        params["Route"].append(params["Route"][0])
        self.compare(data, error="duplicate desktop route")
        data = graph()
        data[0]["info"]["params"]["Profile"].append({"name": "off"})
        self.compare(data, error="ambiguous desktop profile")

    def test_off_is_not_evidence_of_routing(self):
        data = graph()[0]
        data["info"]["params"] = {"Profile": [{"name": "off"}]}
        out = self.compare([data])
        self.assertIn("Profile off", out)
        self.assertIn("No reported routes", out)
        self.assertIn("No matched ALSA nodes", out)

    def test_reject_malformed_ambiguous_and_excess_input(self):
        raw = json.dumps(graph())
        for payload, error in (
            ("{}", "invalid desktop snapshot"),
            (raw + raw, "invalid desktop snapshot"),
            (raw.replace('"api.alsa.card": 9', '"api.alsa.card": 1, "api.alsa.card": 9'),
             "invalid desktop snapshot"),
            (json.dumps(graph() * 2), "duplicate desktop object"),
            (json.dumps([{"id": n, "type": "Other"} for n in range(4097)]), "too many desktop objects"),
            (" " * 2097153, "desktop snapshot too large"),
        ):
            with self.subTest(error=error):
                self.cli("--compare", answer=payload, error=error)
                self.assertEqual(self.operations, [])
        data = graph()
        data[0]["info"]["params"]["Profile"][0]["name"] = "name\n\x1b[31m"
        self.compare(data, error="invalid desktop label")
        self.assertNotIn("\x1b", self.diagnostic)

    def test_input_timeout_and_bad_encoding(self):
        with subprocess.Popen([self.binary, "--compare"], cwd=BUILD, stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, env={}) as task:
            try:
                task.stdin.write(b"[")
                task.stdin.flush()
                self.assertEqual(task.wait(timeout=4), 1)
                self.assertIn(b"desktop snapshot timed out", task.stderr.read())
            finally:
                if task.poll() is None:
                    task.kill()
        result = subprocess.run([self.binary, "--compare"], cwd=BUILD, input=b"[\xff]",
                                capture_output=True, env={}, timeout=3)
        self.assertEqual(result.returncode, 1)
        self.assertIn(b"invalid desktop snapshot", result.stderr)

    def test_executable_boundary(self):
        imports = subprocess.check_output(["readelf", "--dyn-syms", "--wide", self.binary],
                                          cwd=BUILD, text=True, timeout=4)
        self.assertIn("snd_ctl_open_lconf", imports)
        for symbol in ("snd_ctl_elem_write", "snd_pcm_open", "snd_ctl_elem_lock",
                       "snd_use_case_", "pw_context_", "pa_context_", "connect@", "system@", "execve@"):
            self.assertNotIn(symbol, imports)


if __name__ == "__main__":
    unittest.main()
