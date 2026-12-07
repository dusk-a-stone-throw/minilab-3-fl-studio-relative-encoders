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
            REC_Control=1925,
            REC_UpdateControl=32,
        )
        self.channels = SimpleNamespace(incEventValue=Mock(side_effect=self.inc_value))
        self.general = SimpleNamespace(processRECEvent=Mock(side_effect=self.apply_value))
        self.visible_value = self.device.getLinkedValue.return_value
        self.handler = self.load()

    def inc_value(self, event_id, delta, resolution):
        # Model the host returning a value in native event units.
        return round(max(0, min(1, self.device.getLinkedValue.return_value + delta * resolution)) * 10000)

    def apply_value(self, event_id, value, flags):
        self.device.getLinkedValue.return_value = value / 10000
        if flags & getattr(self.midi, 'REC_UpdateControl', 32):
            self.visible_value = value / 10000

    def load(self):
        with patch.dict(sys.modules, {
            'channels': self.channels, 'device': self.device,
            'general': self.general, 'midi': self.midi, 'ui': SimpleNamespace(),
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
        self.channels.incEventValue.assert_called_once_with(12345, 1, 1 / 127)
        self.general.processRECEvent.assert_called_once_with(12345, 2579, 1957)
        self.assertEqual(self.visible_value, 0.2579)
        self.device.getLinkedValue.return_value = 0.75
        self.assertTrue(self.turn(63).handled)
        self.assertEqual(self.device.getLinkedValue.call_count, 4)
        self.general.processRECEvent.assert_called_with(12345, 7421, 1957)

    def test_ui_flag_uses_the_hosts_symbol_if_it_differs_from_manual_value(self):
        self.midi.REC_UpdateControl = 16
        self.handler = self.load()
        self.assertTrue(self.turn(65).handled)
        self.general.processRECEvent.assert_called_once_with(12345, 2579, 1925 | 16)
        self.assertEqual(self.visible_value, 0.2579)

    def test_learning_and_other_controls_pass_through(self):
        self.device.findEventID.return_value = -1
        self.assertFalse(self.turn(65).handled)
        self.device.findEventID.assert_called_once()
        for event in (self.turn(65, cc=103), self.turn(65, status=0xB1), self.turn(64)):
            self.assertFalse(event.handled)
        self.assertEqual(self.device.findEventID.call_count, 1)
        self.general.processRECEvent.assert_not_called()

    def test_outward_steps_at_limits_are_consumed(self):
        self.device.getLinkedValue.return_value = 0
        self.assertTrue(self.turn(63).handled)
        self.device.getLinkedValue.return_value = 1
        self.assertTrue(self.turn(65).handled)
        self.general.processRECEvent.assert_not_called()
        self.assertTrue(self.turn(63).handled)
        self.general.processRECEvent.assert_called_once()

    def test_constants_and_encoder_missing_from_midi_module(self):
        self.midi = SimpleNamespace()
        self.handler = self.load()
        self.device.findEventID.return_value = 0x7FFFFFFF
        self.assertFalse(self.turn(65).handled)
        self.device.findEventID.assert_called_once_with((237 << 22) | 102, 1)
        self.general.processRECEvent.assert_not_called()
        self.device.findEventID.return_value = 12345
        self.assertTrue(self.turn(65).handled)
        self.general.processRECEvent.assert_called_once_with(12345, 2579, 1957)

    def test_missing_api_or_port_preserves_event(self):
        self.device.getPortNumber.return_value = -1
        self.assertFalse(self.turn(65).handled)
        self.device.getPortNumber.return_value = 236
        apply_value = self.general.processRECEvent
        del self.general.processRECEvent
        self.handler = self.load()
        self.assertFalse(self.turn(65).handled)
        self.device.findEventID.assert_not_called()
        apply_value.assert_not_called()
