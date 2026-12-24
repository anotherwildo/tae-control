"""Fake MIDI link for trying the interface without the unit (`--demo`).
SysEx goes to a simulated Tube Amp Expander, so the editor pages work too."""
import queue
import time

from .device import FakeUnit
from .model import Port


class SysExEvent:
    def __init__(self, data):
        self.data = data


class DemoMidi:
    def __init__(self):
        self.incoming = queue.Queue()
        self.device = None
        self.sent = []
        self.unit = FakeUnit()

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
        if self.device and "WAZA" in self.device.client:
            self.unit.receive(bytes(data))
            while self.unit.outbox:
                self.incoming.put((time.time(), SysExEvent(self.unit.outbox.popleft())))

    def tap(self, ch, cc, bpm):
        self.sent.append(("tap", ch, cc, bpm))

    def close(self):
        pass


class FakeTone3000:
    """Stand-in for the TONE3000 client so the Get IRs tab can be tried offline."""

    def __init__(self, client_id=""):
        self.client_id = client_id or "demo"
        self.signed_in = True

    def sign_out(self):
        self.signed_in = False

    def start_sign_in(self):
        raise RuntimeError("Demo mode doesn't connect to TONE3000.")

    def search(self, query, instrument="all", page=1):
        from .irsources import Tone
        rows = [
            ("Greenback 4x12 – SM57/R121 set", "cabcollector", "t3k", 24, 18234),
            ("Mesa 2x12 V30 Rectifier", "riffmachine", "cc-by", 12, 9120),
            ("Ampeg SVT 8x10 – 3 mics", "lowendlou", "t3k", 6, 7311),
            ("Fender Deluxe Reverb 1x12", "tweedtone", "cc-by", 9, 5402),
            ("Bass 4x10 + DI blend", "groovebass", "cc0", 4, 3120),
            ("Vox AC30 Blue 2x12", "britjangle", "t3k", 8, 2980),
        ]
        if instrument == "bass":
            rows = [r for r in rows if "Bass" in r[0] or "Ampeg" in r[0]]
        elif instrument == "guitar":
            rows = [r for r in rows if not ("Bass" in r[0] or "Ampeg" in r[0])]
        return [Tone(id=i + 1, title=t, creator=c, description="Demo entry.", license=l,
                     irs=n, downloads=d, url="https://www.tone3000.com")
                for i, (t, c, l, n, d) in enumerate(rows)], 1

    def download_tone(self, tone, library, progress=lambda i, n: None):
        raise RuntimeError("Demo mode doesn't download from TONE3000.")
