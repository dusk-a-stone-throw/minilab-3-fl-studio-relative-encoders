import contextlib
import io
from pathlib import Path
import runpy
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch


SCRIPT = Path(__file__).resolve().parents[1] / 'relative' / 'device_MiniLab3Relative.py'


class RelativeEncodersTest(unittest.TestCase):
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
        self.settings = SimpleNamespace(**runpy.run_path(str(SCRIPT.with_name('MiniLab3RelativeSettings.py'))))
        self.visible_value = self.device.getLinkedValue.return_value
        self.handler = self.load()

    def inc_value(self, event_id, delta, resolution):
        # Model the host returning a value in native event units.
        return round(max(0, min(1, self.device.getLinkedValue.return_value + delta * resolution)) * 10000)

    def apply_value(self, event_id, value, flags):
        self.device.getLinkedValue.return_value = value / 10000
        if flags & getattr(self.midi, 'REC_UpdateControl', 32):
            self.visible_value = value / 10000

    def load(self, mouse=None):
        self.ui = SimpleNamespace(getVersion=lambda mode: '26.1.4')
        self.device.getName = lambda: 'Minilab3 MIDI'
        modules = {
            'channels': self.channels, 'device': self.device,
            'general': self.general, 'midi': self.midi, 'ui': self.ui,
            'MiniLab3RelativeSettings': self.settings,
            '_minilab3_mouse': mouse,
        }
        with patch.dict(sys.modules, modules):
            self.script = runpy.run_path(str(SCRIPT))
        return self.script['OnControlChange']

    def turn(self, value, cc=102, status=0xB0):
        event = SimpleNamespace(status=status, data1=cc, data2=value, port=0, handled=False)
        with contextlib.redirect_stdout(io.StringIO()) as output:
            self.handler(event)
        self.log = output.getvalue()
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
        for event in (self.turn(65, cc=101), self.turn(65, cc=110),
                      self.turn(65, status=0xB1), self.turn(64)):
            self.assertFalse(event.handled)
        self.assertEqual(self.device.findEventID.call_count, 1)
        self.general.processRECEvent.assert_not_called()

    def test_all_eight_ccs_adjust_their_own_current_link(self):
        values = {cc: 0.25 for cc in range(102, 110)}
        self.midi.EncodeRemoteControlID.side_effect = lambda port, channel, cc: cc + 1000
        self.device.findEventID.side_effect = lambda control, flags: control - 1000
        self.device.getLinkedValue.side_effect = values.__getitem__
        self.channels.incEventValue.side_effect = lambda cc, delta, res: round((values[cc] + delta * res) * 10000)
        self.general.processRECEvent.side_effect = lambda cc, value, flags: values.update({cc: value / 10000})
        for cc in values:
            with self.subTest(cc=cc):
                before = values.copy()
                self.assertTrue(self.turn(65, cc=cc).handled)
                self.assertEqual(values, {**before, cc: 0.2579})
                values[cc] = 0.75
                self.assertTrue(self.turn(63, cc=cc).handled)
                self.assertEqual(values, {**before, cc: 0.7421})

    def test_acceleration_is_per_encoder_and_resets_on_reversal_pause_and_relink(self):
        self.settings.FAST_STEP_MULTIPLIER = 3
        self.handler = self.load()
        clock = Mock(side_effect=[1.0, 1.01, 1.02, 1.03, 1.04, 1.10, 1.11])
        with patch.dict(self.handler.__globals__, {'monotonic': clock}):
            for value, cc in ((65, 102), (65, 103), (65, 102), (63, 102), (63, 102), (63, 102)):
                self.turn(value, cc=cc)
            self.device.findEventID.return_value = 456
            self.turn(63)
        steps = [call.args[1] for call in self.channels.incEventValue.call_args_list]
        self.assertEqual(steps, [1, 1, 3, -1, -3, -1, -1])

    def test_external_reset_during_burst_discards_remaining_steps_until_pause(self):
        self.settings.FAST_STEP_MULTIPLIER = 3
        self.handler = self.load()
        clock = Mock(return_value=1.0)
        with patch.dict(self.handler.__globals__, {'monotonic': clock}):
            self.visible_value = self.device.getLinkedValue.return_value = 0
            self.turn(65)
            clock.return_value += 0.01
            self.turn(65)
            self.visible_value = self.device.getLinkedValue.return_value = 0
            clock.return_value += 0.01
            self.assertTrue(self.turn(65).handled)
            self.assertIn('skipped=external-overwrite', self.log)
            for _ in range(90):
                clock.return_value += 0.01
                self.assertTrue(self.turn(65).handled)
            self.assertIn('skipped=external-overwrite-burst', self.log)
            self.assertEqual(self.visible_value, 0)
            self.assertEqual(self.general.processRECEvent.call_count, 2)

            clock.return_value += 0.20
            self.assertTrue(self.turn(65).handled)
            self.channels.incEventValue.assert_called_with(12345, 1, 1 / 127)
            self.assertEqual(self.visible_value, 0.0079)
            self.assertIn('before=0.000000 after=0.007900', self.log)

    def test_external_edit_in_pause_is_followed_and_other_encoder_is_independent(self):
        clock = Mock(side_effect=[1.0, 1.01, 1.02, 1.25])
        with patch.dict(self.handler.__globals__, {'monotonic': clock}):
            self.turn(65)
            self.device.getLinkedValue.return_value = 0
            self.turn(65)
            self.assertIn('skipped=external-overwrite', self.log)
            self.device.findEventID.return_value = 67890
            self.turn(65, cc=103)
            self.general.processRECEvent.assert_called_with(67890, 79, 1957)
            self.device.findEventID.return_value = 12345
            self.device.getLinkedValue.return_value = 0.5
            self.turn(63)
            self.assertIn('before=0.500000 after=0.492100', self.log)

    def test_startup_logs_burst_guard_and_enabled_diagnostics(self):
        with contextlib.redirect_stdout(io.StringIO()) as output:
            self.script['OnInit']()
        self.assertIn('burst_guard_ms=180 log_events=True', output.getvalue())

    def test_native_mouse_guard_resumes_immediately_from_actual_value(self):
        self.settings.FAST_STEP_MULTIPLIER = 3
        button_down = Mock(return_value=False)
        self.handler = self.load(SimpleNamespace(primary_button_down=button_down))
        with contextlib.redirect_stdout(io.StringIO()) as output:
            self.script['OnInit']()
        self.assertIn("mouse_guard='win32' burst_guard_ms=0 log_events=True", output.getvalue())

        clock = Mock(side_effect=[1.0, 1.01, 1.02])
        with patch.dict(self.handler.__globals__, {'monotonic': clock}):
            self.turn(65, cc=103)
            self.turn(65, cc=103)
            self.visible_value = self.device.getLinkedValue.return_value = 0
            button_down.return_value = True
            for _ in range(90):
                self.assertTrue(self.turn(65, cc=103).handled)
            self.assertIn('skipped=mouse-held', self.log)
            self.assertEqual(self.visible_value, 0)
            self.assertEqual(self.general.processRECEvent.call_count, 2)

            button_down.return_value = False
            self.assertTrue(self.turn(65, cc=103).handled)
            self.channels.incEventValue.assert_called_with(12345, 1, 1 / 127)
            self.assertIn('before=0.000000 after=0.007900', self.log)

    def test_native_mouse_guard_preserves_unlinked_and_other_midi_events(self):
        button_down = Mock(return_value=True)
        self.handler = self.load(SimpleNamespace(primary_button_down=button_down))
        self.device.findEventID.return_value = -1
        self.assertFalse(self.turn(65).handled)
        self.assertFalse(self.turn(65, cc=110).handled)
        button_down.assert_not_called()
        self.general.processRECEvent.assert_not_called()

    def test_outward_steps_at_limits_are_consumed(self):
        clock = Mock(side_effect=[1.0, 2.0, 2.01])
        with patch.dict(self.handler.__globals__, {'monotonic': clock}):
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
