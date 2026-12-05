"""MIDI link to the Tube Amp Expander through the ALSA sequencer."""
from __future__ import annotations

import queue
import threading
import time
from dataclasses import dataclass

from alsa_midi import (ALSAError, ControlChangeEvent, PortCaps, PortType,
                       ProgramChangeEvent, SequencerClient, SysExEvent)

from .model import APP_NAME

DEVICE_HINTS = ("waza", "tube amp", "tae")


@dataclass(frozen=True)
class Port:
    client_id: int
    port_id: int
    client: str
    name: str

    @property
    def key(self) -> str:
        return f"{self.client}::{self.name}"

    @property
    def addr(self):
        return (self.client_id, self.port_id)

    @property
    def looks_like_tae(self) -> bool:
        text = f"{self.client} {self.name}".lower()
        return any(h in text for h in DEVICE_HINTS)


class Midi:
    def __init__(self):
        self.client = SequencerClient(APP_NAME)
        self.port = self.client.create_port(
            "TAE link",
            PortCaps.READ | PortCaps.WRITE | PortCaps.SUBS_READ | PortCaps.SUBS_WRITE,
            PortType.MIDI_GENERIC | PortType.APPLICATION)
        self.incoming: queue.Queue = queue.Queue()
        self.device: Port | None = None
        self._lock = threading.Lock()
        self._running = True
        threading.Thread(target=self._loop, daemon=True).start()

    def list_ports(self) -> list[Port]:
        with self._lock:
            infos = self.client.list_ports(output=True)
        return [Port(p.client_id, p.port_id, p.client_name, p.name)
                for p in infos if p.client_id != self.client.client_id]

    def connect(self, dev: Port) -> None:
        with self._lock:
            if self.device and self.device.addr != dev.addr:
                for fn in (self.port.disconnect_to, self.port.disconnect_from):
                    try:
                        fn(self.device.addr)
                    except ALSAError:
                        pass
            self.port.connect_to(dev.addr)
            try:  # receive too, if the port can send to us
                self.port.connect_from(dev.addr)
            except ALSAError:
                pass
            self.device = dev

    def forget(self) -> None:
        self.device = None

    # --------------------------------------------------------------- send
    def _out(self, ev) -> None:
        if not self.device:
            raise RuntimeError("No Tube Amp Expander connected")
        with self._lock:
            self.client.event_output(ev, port=self.port, dest=self.device.addr)
            self.client.drain_output()

    def program_change(self, channel: int, pc: int) -> None:
        self._out(ProgramChangeEvent(channel=channel - 1, value=pc - 1))

    def control_change(self, channel: int, cc: int, value: int) -> None:
        self._out(ControlChangeEvent(channel=channel - 1, param=cc, value=value))

    def sysex(self, data: bytes) -> None:
        self._out(SysExEvent(data))

    def tap(self, channel: int, cc: int, bpm: int) -> None:
        """Send four taps at the given tempo (blocks for ~3 beats)."""
        gap = 60.0 / max(20, min(bpm, 300))
        for i in range(4):
            self.control_change(channel, cc, 127)
            if i < 3:
                time.sleep(gap)

    def close(self) -> None:
        self._running = False
        try:
            self.client.close()
        except ALSAError:
            pass

    # ------------------------------------------------------------ receive
    def _loop(self) -> None:
        while self._running:
            try:
                ev = self.client.event_input(timeout=0.2)
            except ALSAError:
                continue
            if ev is not None:
                self.incoming.put((time.time(), ev))
