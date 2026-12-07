import contextlib
import io
from pathlib import Path
import runpy
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch


SCRIPT = Path(__file__).resolve().parents[1] / 'prototype' / 'device_MiniLab3K1Prototype.py'


class K1PrototypeTest(unittest.TestCase):
    def setUp(self):
        self.device = SimpleNamespace(
            getPortNumber=Mock(return_value=236),
            findEventID=Mock(return_value=12345),
            getLinkedValue=Mock(return_value=0.25),
        )
        self.midi = SimpleNamespace(
            EncodeRemoteControlID=Mock(return_value=10001),
            REC_InvalidID=-1,
            REC_MIDIController=900,
            II_Increment=1,
        )
        self.automate = Mock()
        self.handler = self.load()

    def load(self):
        with patch.dict(sys.modules, {
            'device': self.device, 'midi': self.midi,
            'mixer': SimpleNamespace(automateEvent=self.automate), 'ui': SimpleNamespace(),
        }):
            return runpy.run_path(str(SCRIPT))['OnControlChange']

    def turn(self, value, cc=102, status=0xB0):
        event = SimpleNamespace(status=status, data1=cc, data2=value, port=0, handled=False)
        with contextlib.redirect_stdout(io.StringIO()):
            self.handler(event)
        return event

    def test_signed_step_uses_configured_port_and_rereads_parameter(self):
        self.assertTrue(self.turn(65).handled)
        self.midi.EncodeRemoteControlID.assert_called_once_with(236, 0, 102)
        self.device.findEventID.assert_called_once_with(10001, 1)
        self.automate.assert_called_once_with(12345, 1, 900, 0, 1, 1 / 127)
        self.device.getLinkedValue.return_value = 0.75
        self.assertTrue(self.turn(63).handled)
        self.assertEqual(self.device.getLinkedValue.call_count, 2)
        self.automate.assert_called_with(12345, -1, 900, 0, 1, 1 / 127)

    def test_learning_and_other_controls_pass_through(self):
        self.device.findEventID.return_value = -1
        self.assertFalse(self.turn(65).handled)
        self.device.findEventID.assert_called_once()
        for event in (self.turn(65, cc=103), self.turn(65, status=0xB1), self.turn(64)):
            self.assertFalse(event.handled)
        self.assertEqual(self.device.findEventID.call_count, 1)
        self.automate.assert_not_called()

    def test_outward_steps_at_limits_are_consumed(self):
        self.device.getLinkedValue.return_value = 0
        self.assertTrue(self.turn(63).handled)
        self.device.getLinkedValue.return_value = 1
        self.assertTrue(self.turn(65).handled)
        self.automate.assert_not_called()
        self.assertTrue(self.turn(63).handled)
        self.automate.assert_called_once()

    def test_missing_api_or_port_preserves_event(self):
        self.device.getPortNumber.return_value = -1
        self.assertFalse(self.turn(65).handled)
        self.device.getPortNumber.return_value = 236
        del self.midi.EncodeRemoteControlID
        self.handler = self.load()
        self.assertFalse(self.turn(65).handled)
        self.device.findEventID.assert_not_called()
        self.automate.assert_not_called()
