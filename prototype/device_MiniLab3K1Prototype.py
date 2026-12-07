# name=MiniLab 3 Relative K1 Prototype

import device
import midi
import mixer
import ui

K1_STATUS = 0xB0
K1_CC = 102
STEP_RESOLUTION = 1 / 127
# findEventID flag for skipping links with mapping formulas.
SKIP_FORMULA_LINKS = 1

_encode_control_id = getattr(midi, 'EncodeRemoteControlID', None)
_required_constants = ('REC_InvalidID', 'REC_MIDIController', 'II_Increment')
_api_available = callable(_encode_control_id) and all(
    hasattr(midi, name) for name in _required_constants
)


def OnInit():
    print('ML3K1 init fl={!r} input={!r} fl_port={} api_available={}'.format(
        ui.getVersion(5), device.getName(), device.getPortNumber(), _api_available,
    ))


def OnControlChange(event):
    if event.status != K1_STATUS or event.data1 != K1_CC or event.data2 not in (63, 65):
        return
    port = device.getPortNumber()
    if not _api_available or port < 0:
        return

    delta = event.data2 - 64
    control_id = _encode_control_id(port, 0, K1_CC)
    event_id = device.findEventID(control_id, SKIP_FORMULA_LINKS)
    if event_id == midi.REC_InvalidID:
        print('ML3K1 no link port={} cc={}'.format(port, K1_CC))
        return

    current = device.getLinkedValue(event_id)
    if not 0 <= current <= 1:
        print('ML3K1 unavailable event_id={} value={}'.format(event_id, current))
        return
    outward = (current == 0 and delta < 0) or (current == 1 and delta > 0)
    if not outward:
        mixer.automateEvent(
            event_id, delta, midi.REC_MIDIController, 0, midi.II_Increment, STEP_RESOLUTION,
        )
    event.handled = True
    print('ML3K1 event_id={} before={:.6f} delta={:+d} limit={}'.format(
        event_id, current, delta, outward,
    ))
