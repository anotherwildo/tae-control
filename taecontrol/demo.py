"""Fake MIDI link for trying the interface without the unit (`--demo`)."""
import queue

from .midi import Port


class DemoMidi:
    def __init__(self):
        self.incoming = queue.Queue()
        self.device = None
        self.sent = []

    def list_ports(self):
        return [Port(14, 0, "Midi Through", "Midi Through Port-0"),
                Port(24, 0, "WAZA Tube Amp Expander", "WAZA Tube Amp Expander MIDI 1")]

    def connect(self, dev):
        self.device = dev

    def forget(self):
        self.device = None

    def program_change(self, ch, pc):
        self.sent.append(("pc", ch, pc))

    def control_change(self, ch, cc, v):
        self.sent.append(("cc", ch, cc, v))

    def sysex(self, data):
        self.sent.append(("sysex", data))

    def tap(self, ch, cc, bpm):
        self.sent.append(("tap", ch, cc, bpm))

    def close(self):
        pass
