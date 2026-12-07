import contextlib
import io
from pathlib import Path
import runpy
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "diagnostics" / "device_MiniLab3Diagnostic.py"


class DiagnosticTest(unittest.TestCase):
    def setUp(self):
        device = SimpleNamespace(
            getName=lambda: "MiniLab 3 (MIDI)",
            getPortNumber=lambda: 23,
            isAssigned=lambda: True,
        )
        ui = SimpleNamespace(getVersion=lambda mode: "test build {}".format(mode))
        with patch.dict(sys.modules, {"device": device, "ui": ui}):
            self.script = runpy.run_path(str(SCRIPT))
        self.output = io.StringIO()
        redirect = contextlib.redirect_stdout(self.output)
        redirect.__enter__()
        self.addCleanup(redirect.__exit__, None, None, None)

    def send(self, status, data1, data2):
        event = SimpleNamespace(
            status=status, data1=data1, data2=data2,
            port=17, timestamp=123, handled=False,
        )
        before = vars(event).copy()
        self.assertIsNone(self.script["OnMidiIn"](event))
        self.assertEqual(vars(event), before)

    def test_standalone_reports_cc_edges_and_channel(self):
        self.script["OnInit"]()
        self.send(0xB0, 0, 0)
        self.send(0xBF, 127, 127)
        lines = self.output.getvalue().splitlines()
        self.assertEqual(lines[0],
                         "ML3DIAG init fl='test build 5' input='MiniLab 3 (MIDI)' "
                         "fl_port=23 output_linked=True")
        self.assertRegex(lines[1], r"^ML3DIAG n=1 elapsed_ms=\d+ timestamp=123 "
                                    r"port=17 status=0xB0 ch=1 cc=0 value=0$")
        self.assertRegex(lines[2], r"^ML3DIAG n=2 elapsed_ms=\d+ timestamp=123 "
                                    r"port=17 status=0xBF ch=16 cc=127 value=127$")

    def test_hook_starts_on_first_cc_and_ignores_notes(self):
        self.send(0x90, 60, 127)
        self.assertEqual(self.output.getvalue(), "")
        self.send(0xB3, 86, 63)
        self.send(0xB3, 86, 65)
        lines = self.output.getvalue().splitlines()
        self.assertEqual(len(lines), 3)
        self.assertTrue(lines[0].startswith("ML3DIAG init"))
        self.assertTrue(lines[1].endswith("ch=4 cc=86 value=63"))
        self.assertTrue(lines[2].endswith("ch=4 cc=86 value=65"))

    def test_optional_raw_mode_reports_other_messages(self):
        self.script["OnMidiIn"].__globals__["LOG_NON_CC"] = True
        self.send(0xE2, 0, 64)
        self.assertIn("status=0xE2 data1=0 data2=64", self.output.getvalue())


if __name__ == "__main__":
    unittest.main()
