"""MIDI link to the Tube Amp Expander on macOS and Windows, through RtMidi
(Linux uses the ALSA sequencer, in midi.py)."""
from __future__ import annotations

import queue
import re
import sys
import threading
import time
from dataclasses import dataclass

from .model import MIDI_NAME, Port


# What arrives, with the names and fields the window knows from alsa_midi.
@dataclass
class SysExEvent:
    data: bytes


@dataclass
class ProgramChangeEvent:
    channel: int
    value: int


@dataclass
class ControlChangeEvent:
    channel: int
    param: int
    value: int


@dataclass
class ClockEvent:
    pass


@dataclass
class ActiveSensingEvent:
    pass


@dataclass
class MidiEvent:
    data: bytes


def event(msg: list[int]):
    kind, ch = msg[0] & 0xF0, msg[0] & 0x0F
    if msg[0] == 0xF0:
        return SysExEvent(bytes(msg))
    if msg[0] == 0xF8:
        return ClockEvent()
    if msg[0] == 0xFE:
        return ActiveSensingEvent()
    if kind == 0xC0:
        return ProgramChangeEvent(ch, msg[1])
    if kind == 0xB0:
        return ControlChangeEvent(ch, msg[1], msg[2])
    return MidiEvent(bytes(msg))


def port_names(raw: list[str], windows: bool) -> list[str]:
    """Names that stay the same when other devices come and go: RtMidi puts each
    port's number at the end of its name on Windows, and that number changes."""
    out: list[str] = []
    for name in raw:
        if windows:
            name = re.sub(r" \d+$", "", name)
        unique, n = name, 1
        while unique in out:
            n += 1
            unique = f"{name} ({n})"
        out.append(unique)
    return out


class Midi:
    def __init__(self, windows: bool | None = None):
        import rtmidi            # here, so Linux packages don't need it
        self._rt = rtmidi
        self._windows = sys.platform == "win32" if windows is None else windows
        # these two only list the ports (making new ones every time would leak)
        self._list_in, self._list_out = rtmidi.MidiIn(name=MIDI_NAME), rtmidi.MidiOut(name=MIDI_NAME)
        self.incoming: queue.Queue = queue.Queue()
        self.device: Port | None = None
        self._in = self._out_dev = None
        self._lock = threading.Lock()          # tap tempo sends from its own thread

    def _names(self, lister) -> list[str]:
        return port_names(lister.get_ports(), self._windows)

    def list_ports(self) -> list[Port]:
        return [Port("out", n, n, n) for n in self._names(self._list_out)]

    def connect(self, dev: Port) -> None:
        if self.device and self.device.addr == dev.addr:
            return
        self.forget()
        out, inp = self._rt.MidiOut(name=MIDI_NAME), None
        try:
            out.open_port(self._names(self._list_out).index(dev.name), "TAE link")
            ins = self._names(self._list_in)
            # receive too, if the device can send to us
            name = dev.name if dev.name in ins else next(
                (n for n in ins if dev.looks_like_tae and Port("in", n, n, n).looks_like_tae), None)
            if name:
                inp = self._rt.MidiIn(name=MIDI_NAME)
                inp.ignore_types(sysex=False, timing=True, active_sense=True)
                inp.set_callback(lambda ev, _data=None: self.incoming.put((time.time(), event(ev[0]))))
                inp.open_port(ins.index(name), "TAE link")
        except (self._rt.RtMidiError, OSError, ValueError) as e:
            for port in (inp, out):
                if port is not None:
                    port.delete()
            raise RuntimeError(
                "another program is using it (BOSS's editor, a DAW or the TAE Control plugin). "
                "Close that first." if self._windows else str(e)) from e
        with self._lock:
            self._in, self._out_dev, self.device = inp, out, dev

    def forget(self) -> None:
        with self._lock:
            ports, self._in, self._out_dev, self.device = (self._in, self._out_dev), None, None, None
        for port in ports:
            if port is not None:
                port.close_port()
                port.delete()

    # --------------------------------------------------------------- send
    def _out(self, msg) -> None:
        with self._lock:
            if self._out_dev is None:
                raise RuntimeError("No Tube Amp Expander connected")
            try:
                self._out_dev.send_message(list(msg))
            except (self._rt.RtMidiError, OSError) as e:
                raise RuntimeError(str(e)) from e

    def program_change(self, channel: int, pc: int) -> None:
        self._out([0xC0 | (channel - 1), pc - 1])

    def control_change(self, channel: int, cc: int, value: int) -> None:
        self._out([0xB0 | (channel - 1), cc, value])

    def sysex(self, data: bytes) -> None:
        self._out(data)

    def tap(self, channel: int, cc: int, bpm: int) -> None:
        """Send four taps at the given tempo (blocks for ~3 beats)."""
        gap = 60.0 / max(20, min(bpm, 300))
        for i in range(4):
            self.control_change(channel, cc, 127)
            if i < 3:
                time.sleep(gap)

    def close(self) -> None:
        self.forget()
