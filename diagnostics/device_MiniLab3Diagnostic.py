# name=MiniLab 3 Raw MIDI Diagnostic

from time import monotonic

import device
import ui

LOG_NON_CC = False
_started_at = None
_sequence = 0


def OnInit():
    global _started_at, _sequence
    _started_at = monotonic()
    _sequence = 0
    print("ML3DIAG init fl={!r} input={!r} fl_port={} output_linked={}".format(
        ui.getVersion(5), device.getName(), device.getPortNumber(),
        bool(device.isAssigned()),
    ))


def OnMidiIn(event):
    global _sequence
    status = event.status
    is_cc = (status & 0xF0) == 0xB0
    if not is_cc and not LOG_NON_CC:
        return

    if _started_at is None:
        OnInit()
    _sequence += 1
    elapsed_ms = round((monotonic() - _started_at) * 1000)
    prefix = "ML3DIAG n={} elapsed_ms={} timestamp={} port={} status=0x{:02X}".format(
        _sequence, elapsed_ms, event.timestamp, event.port, status,
    )
    if is_cc:
        print("{} ch={} cc={} value={}".format(
            prefix, (status & 0x0F) + 1, event.data1, event.data2,
        ))
    else:
        print("{} data1={} data2={}".format(prefix, event.data1, event.data2))
