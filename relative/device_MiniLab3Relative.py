# name=MiniLab 3 Relative Encoders

from time import monotonic

import channels
import device
import general
import midi
import ui

from MiniLab3RelativeSettings import (
    FAST_INTERVAL_MS, FAST_STEP_MULTIPLIER, LOG_EVENTS, STEP_RESOLUTION,
)

ENCODER_STATUS = 0xB0
ENCODER_CCS = range(102, 110)
VK_LBUTTON = 0x01
VK_RBUTTON = 0x02
SM_SWAPBUTTON = 23
# findEventID flag for skipping links with mapping formulas.
SKIP_FORMULA_LINKS = 1
INVALID_EVENT_ID = getattr(midi, 'REC_InvalidID', 0x7FFFFFFF)
# Image-Line REC_Control flags, with the value already in native REC units.
REC_CONTROL = getattr(midi, 'REC_Control', 1 | 4 | 32 | 128 | 256 | 512 | 1024)
REC_UPDATE_CONTROL = getattr(midi, 'REC_UpdateControl', 32)
REC_FLAGS = REC_CONTROL | REC_UPDATE_CONTROL

_encode_control_id = getattr(midi, 'EncodeRemoteControlID', None)
_required_functions = (
    (device, 'findEventID'), (device, 'getLinkedValue'),
    (channels, 'incEventValue'), (general, 'processRECEvent'),
)
_missing_api = [name for module, name in _required_functions
                if not callable(getattr(module, name, None))]
_last_turn = {}

try:
    from ctypes import WinDLL, c_int, c_short

    _user32 = WinDLL('user32')
    _get_mouse_state = _user32.GetAsyncKeyState
    _get_mouse_state.argtypes = (c_int,)
    _get_mouse_state.restype = c_short
    _primary_button = VK_RBUTTON if _user32.GetSystemMetrics(SM_SWAPBUTTON) else VK_LBUTTON
    _mouse_guard_status = 'win32'
except (ImportError, OSError, AttributeError) as error:
    _get_mouse_state = None
    _mouse_guard_status = 'unavailable: {}'.format(error)


def OnInit():
    _last_turn.clear()
    print(
        'ML3REL init fl={!r} input={!r} fl_port={} rec_flags={} missing_api={} '
        'mouse_guard={!r} log_events={}'.format(
            ui.getVersion(5), device.getName(), device.getPortNumber(), REC_FLAGS, _missing_api,
            _mouse_guard_status, LOG_EVENTS,
        )
    )


def OnControlChange(event):
    cc = event.data1
    if event.status != ENCODER_STATUS or cc not in ENCODER_CCS or event.data2 not in (63, 65):
        return
    port = device.getPortNumber()
    if _missing_api or port < 0:
        return

    delta = event.data2 - 64
    if callable(_encode_control_id):
        control_id = _encode_control_id(port, 0, cc)
    else:
        # Remote Control ID packs the one-based port above the MIDI channel and CC.
        control_id = ((port + 1) << 22) | cc
    event_id = device.findEventID(control_id, SKIP_FORMULA_LINKS)
    if event_id in (-1, INVALID_EVENT_ID):
        _last_turn.pop(cc, None)
        if LOG_EVENTS:
            print('ML3REL no link port={} cc={}'.format(port, cc))
        return

    if _get_mouse_state is not None and _get_mouse_state(_primary_button) & 0x8000:
        # Consume this step so neither the script nor FL's default CC path applies it.
        event.handled = True
        _last_turn.clear()
        if LOG_EVENTS:
            print('ML3REL cc={} event_id={} delta={:+d} skipped=mouse-held'.format(cc, event_id, delta))
        return

    current = device.getLinkedValue(event_id)
    if not 0 <= current <= 1:
        _last_turn.pop(cc, None)
        if LOG_EVENTS:
            print('ML3REL unavailable cc={} event_id={} value={}'.format(cc, event_id, current))
        return
    outward = (current == 0 and delta < 0) or (current == 1 and delta > 0)
    event.handled = True
    if outward:
        _last_turn.pop(cc, None)
    else:
        if FAST_STEP_MULTIPLIER > 1:
            now = monotonic()
            previous = _last_turn.get(cc)
            _last_turn[cc] = (now, event_id, delta)
            if (previous and previous[1:] == (event_id, delta)
                    and (now - previous[0]) * 1000 <= FAST_INTERVAL_MS):
                delta *= FAST_STEP_MULTIPLIER
        new_value = channels.incEventValue(event_id, delta, STEP_RESOLUTION)
        general.processRECEvent(event_id, new_value, REC_FLAGS)
    if not LOG_EVENTS:
        return

    after = device.getLinkedValue(event_id) if not outward else current
    get_name = getattr(device, 'getLinkedParamName', None)
    try:
        name = get_name(event_id) if callable(get_name) else None
    except RuntimeError:
        name = None
    print('ML3REL cc={} event_id={} before={:.6f} after={:.6f} delta={:+d} limit={} target={!r}'.format(
        cc, event_id, current, after, delta, outward, name,
    ))
