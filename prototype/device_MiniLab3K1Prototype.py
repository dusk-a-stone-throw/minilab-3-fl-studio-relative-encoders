# name=MiniLab 3 Relative K1 Prototype

import channels
import device
import general
import midi
import ui

K1_STATUS = 0xB0
K1_CC = 102
STEP_RESOLUTION = 1 / 127
# findEventID flag for skipping links with mapping formulas.
SKIP_FORMULA_LINKS = 1
INVALID_EVENT_ID = getattr(midi, 'REC_InvalidID', 0x7FFFFFFF)
# Image-Line REC_Control flags, with the value already in native REC units.
REC_CONTROL = getattr(midi, 'REC_Control', 1 | 4 | 32 | 128 | 256 | 512 | 1024)

_encode_control_id = getattr(midi, 'EncodeRemoteControlID', None)
_required_functions = (
    (device, 'findEventID'), (device, 'getLinkedValue'),
    (channels, 'incEventValue'), (general, 'processRECEvent'),
)
_missing_api = [name for module, name in _required_functions
                if not callable(getattr(module, name, None))]


def OnInit():
    print('ML3K1 init revision=2 fl={!r} input={!r} fl_port={} missing_api={}'.format(
        ui.getVersion(5), device.getName(), device.getPortNumber(), _missing_api,
    ))


def OnControlChange(event):
    if event.status != K1_STATUS or event.data1 != K1_CC or event.data2 not in (63, 65):
        return
    port = device.getPortNumber()
    if _missing_api or port < 0:
        return

    delta = event.data2 - 64
    if callable(_encode_control_id):
        control_id = _encode_control_id(port, 0, K1_CC)
    else:
        # Remote Control ID packs the one-based port above the MIDI channel and CC.
        control_id = ((port + 1) << 22) | K1_CC
    event_id = device.findEventID(control_id, SKIP_FORMULA_LINKS)
    if event_id in (-1, INVALID_EVENT_ID):
        print('ML3K1 no link port={} cc={}'.format(port, K1_CC))
        return

    current = device.getLinkedValue(event_id)
    if not 0 <= current <= 1:
        print('ML3K1 unavailable event_id={} value={}'.format(event_id, current))
        return
    outward = (current == 0 and delta < 0) or (current == 1 and delta > 0)
    event.handled = True
    if not outward:
        new_value = channels.incEventValue(event_id, delta, STEP_RESOLUTION)
        general.processRECEvent(event_id, new_value, REC_CONTROL)
    after = device.getLinkedValue(event_id) if not outward else current
    print('ML3K1 event_id={} before={:.6f} after={:.6f} delta={:+d} limit={}'.format(
        event_id, current, after, delta, outward,
    ))
