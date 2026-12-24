"""Runs the editor over real MIDI on a Mac, with the simulated unit behind ports
named like the real one's (the build runs this)."""
import queue
import threading
import time

import rtmidi

from taecontrol import protocol as pr
from taecontrol.device import FakeUnit, Session
from taecontrol.midi_portable import Midi

NAME = "WAZA Tube Amp Expander"
unit, inbox = FakeUnit(), queue.Queue()
hears, says = rtmidi.MidiIn(name="Test unit"), rtmidi.MidiOut(name="Test unit")
hears.ignore_types(sysex=False)
hears.set_callback(lambda ev, _: inbox.put(ev[0]))
hears.open_virtual_port(NAME)
says.open_virtual_port(NAME)
others = []


def answer():
    while (msg := inbox.get()) is not None:
        if msg[0] != 0xF0:
            others.append(msg)
            continue
        unit.receive(bytes(msg))
        while unit.outbox:
            says.send_message(list(unit.outbox.popleft()))


threading.Thread(target=answer, daemon=True).start()
time.sleep(0.5)
midi = Midi()
ports = midi.list_ports()
print("ports:", [p.name for p in ports])
midi.connect(next(p for p in ports if p.looks_like_tae))
session = Session(midi.sysex, print)


def run(until, what):
    end = time.time() + 30
    while not until():
        assert time.time() < end and session.state != "failed", what
        while not midi.incoming.empty():
            session.feed(midi.incoming.get()[1].data)
        session.tick()
        time.sleep(0.002)


session.connect()
run(lambda: session.state == "ready", "connecting")
assert session.rig_names == FakeUnit.NAMES, session.rig_names
session.write_rig(3, "MAC TEST")
run(lambda: session.rig_names[3] == "MAC TEST", "writing a rig")
p = pr.RIG["rev.sw"]
session.select_rig(1)
run(lambda: not session.busy and session.value(p) is not None, "reading a rig")
session.set(p, 0)
time.sleep(0.5)
session.tick()
time.sleep(0.5)
assert unit.mem[pr.area_base("rig", None) + p.offset] == 0
midi.program_change(1, 5)
midi.control_change(2, 80, 127)
time.sleep(0.5)
assert others == [[0xC0, 4], [0xB1, 80, 127]], others
session.disconnect()
time.sleep(0.5)
assert not unit.editor_mode
midi.close()
print("the editor works over MIDI")
