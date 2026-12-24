"""The macOS and Windows MIDI link, against a stand-in for RtMidi with the
simulated unit on the other end, and what each system does its own way."""
import sys
import time
import types

import pytest

from taecontrol import device, protocol as pr
from taecontrol.model import Port, Settings

UNIT = "WAZA Tube Amp Expander"


class FakeError(Exception):
    pass


@pytest.fixture
def rt(monkeypatch):
    mod = types.SimpleNamespace(ins=[UNIT], outs=[UNIT], made=[], busy=False,
                                unit=device.FakeUnit(), RtMidiError=FakeError)

    class PortDev:
        def __init__(self, name=""):
            self.opened, self.sent, self.deleted, self.cb = None, [], False, None
            mod.made.append(self)

        def get_ports(self):
            return list(mod.ins if isinstance(self, In) else mod.outs)

        def open_port(self, i, name):
            if mod.busy:
                raise FakeError("busy")
            self.opened = self.get_ports()[i]

        def close_port(self):
            pass

        def delete(self):
            self.deleted = True

    class In(PortDev):
        def ignore_types(self, sysex, timing, active_sense):
            assert not sysex

        def set_callback(self, cb):
            self.cb = lambda msg: cb((list(msg), 0.0), None)

    class Out(PortDev):
        def send_message(self, m):
            if self.opened not in mod.outs:
                raise FakeError("gone")
            self.sent.append(m)
            if m[0] == 0xF0:
                mod.unit.receive(bytes(m))
                while mod.unit.outbox:
                    mod.open(In).cb(mod.unit.outbox.popleft())

    mod.MidiIn, mod.MidiOut = In, Out
    mod.open = lambda cls: next((p for p in mod.made if type(p) is cls and p.opened
                                 and not p.deleted), None)
    monkeypatch.setitem(sys.modules, "rtmidi", mod)
    return mod


def run(midi, session, until):
    end = time.time() + 10
    while not until() and time.time() < end:
        while not midi.incoming.empty():
            session.feed(midi.incoming.get()[1].data)
        session.tick()
        time.sleep(0.001)
    assert until()


def test_the_editor_works_over_it(rt):
    from taecontrol.midi_portable import Midi
    midi = Midi(windows=False)
    port, = midi.list_ports()
    assert port.looks_like_tae and port.key == f"{UNIT}::{UNIT}"
    midi.connect(port)
    s = device.Session(midi.sysex)
    s.connect()
    run(midi, s, lambda: s.state == "ready")
    assert s.rig_names[0] == "CLEAN PLEXI" and rt.unit.editor_mode
    s.disconnect()
    assert not rt.unit.editor_mode
    midi.program_change(1, 5)
    midi.control_change(16, 80, 127)
    assert rt.open(rt.MidiOut).sent[-2:] == [[0xC0, 4], [0xBF, 80, 127]]
    cb = rt.open(rt.MidiIn).cb
    for msg in ([0xC2, 7], [0xB0, 1, 2], [0x90, 60, 1]):
        cb(msg)
    evs = [midi.incoming.get_nowait()[1] for _ in range(3)]
    assert (evs[0].channel, evs[0].value) == (2, 7) and (evs[1].param, evs[1].value) == (1, 2)
    assert [type(e).__name__ for e in evs] == ["ProgramChangeEvent", "ControlChangeEvent", "MidiEvent"]
    midi.close()
    assert not rt.open(rt.MidiIn) and not rt.open(rt.MidiOut)
    with pytest.raises(RuntimeError):
        midi.sysex(b"\xF0\xF7")


def test_windows_port_numbers_and_a_port_in_use(rt):
    from taecontrol.midi_portable import Midi
    rt.outs, rt.ins = ["Microsoft GS Wavetable Synth 0", f"{UNIT} 1"], [f"{UNIT} 0"]
    midi = Midi(windows=True)
    port = midi.list_ports()[1]
    assert port.name == UNIT
    rt.busy = True
    with pytest.raises(RuntimeError, match="another program"):
        midi.connect(port)
    assert midi.device is None
    rt.busy = False
    midi.connect(port)
    assert rt.open(rt.MidiIn).opened == f"{UNIT} 0" and rt.open(rt.MidiOut).opened == f"{UNIT} 1"


def test_unplugging_while_the_editor_is_connected(rt, tmp_path, monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    from PySide6.QtWidgets import QApplication
    from taecontrol import gui, irsources
    from taecontrol.midi_portable import Midi
    monkeypatch.setattr(irsources, "_get", lambda *a, **k: (_ for _ in ()).throw(OSError("offline")))
    app = QApplication.instance() or QApplication([])
    midi = Midi(windows=False)
    win = gui.MainWindow(midi, Settings())
    assert "Connected" in win.dev_label.text()
    win.connect_editor()
    end = time.time() + 10
    while win.session.state != "ready" and time.time() < end:
        win._drain_midi()
        time.sleep(0.001)
    assert win.session.state == "ready"
    rt.ins = rt.outs = []
    win.refresh_devices(auto=True)
    assert win.session.state == "offline" and "not found" in win.dev_label.text()
    rt.ins = rt.outs = [UNIT]
    rt.busy = True
    win.refresh_devices(auto=True)
    assert "can't be opened" in win.dev_label.text()
    rt.busy = False
    win.refresh_devices(auto=True)
    assert "Connected" in win.dev_label.text()
    win.close()
    app.aboutToQuit.emit()


def test_files_go_where_each_system_keeps_them(monkeypatch, tmp_path):
    from taecontrol import model
    for v in ("XDG_DATA_HOME", "XDG_CONFIG_HOME"):
        monkeypatch.delenv(v, raising=False)
    monkeypatch.setattr(model.Path, "home", classmethod(lambda c: tmp_path))
    monkeypatch.setenv("APPDATA", str(tmp_path / "Roaming"))
    want = {"darwin": ("Library/Application Support",) * 2, "win32": ("Roaming",) * 2,
            "linux": (".config", ".local/share")}
    for system, (config, data) in want.items():
        monkeypatch.setattr(sys, "platform", system)
        assert model.config_dir() == tmp_path / config / "tae-control"
        assert model.data_dir() == tmp_path / data / "tae-control"


def test_accents_survive(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    s = Settings(slots={"1": "Séance 4x12 – ribbon.wav"})
    s.save()
    assert Settings.load().slots == s.slots
    assert Port("out", "x", "x", "BOSS TAE").looks_like_tae and pr.NUM_RIGS == 10
