import json
import struct
import time
import zipfile

import numpy as np
import pytest

from taecontrol import device, editor_spec, irsources, protocol as pr
from taecontrol.sysex import checksum


# -------------------------------------------------------------- protocol
def test_address_math_roundtrip():
    for a in (0x10000000, 0x10017F7F, 0x605F0000, 0x7F000104):
        assert pr.to_addr7(pr.to_linear(a)) == a
    assert pr.add(0x1000007F, 1) == 0x10000100   # 7-bit carry


def test_dt1_matches_roland_format():
    m = pr.dt1(pr.CMD_EDITOR_MODE, b"\x01")
    assert m[:8] == bytes([0xF0, 0x41, 0x10, 0x00, 0x00, 0x00, 0x59, 0x12])
    assert m[8:12] == bytes([0x7F, 0x00, 0x00, 0x01]) and m[12] == 0x01
    assert m[-2] == checksum(m[8:-2]) and m[-1] == 0xF7
    assert pr.parse_dt1(m) == (pr.to_linear(pr.CMD_EDITOR_MODE), b"\x01")


def test_rq1_size_is_7bit():
    m = pr.rq1(0x10000000, 300)
    assert m[7] == 0x11 and m[12:16] == bytes([0, 0, 2, 44])
    assert pr.parse_rq1(m) == (pr.to_linear(0x10000000), 300)


@pytest.mark.parametrize("pid,value", [
    ("delay.time", 1999), ("delay.time", 2018), ("rev.tone", -37),
    ("spout_eq.peq_low_gain", -20), ("comp.ratio", 17), ("com.name", "HELLO RIG")])
def test_encode_decode(pid, value):
    p = pr.RIG[pid]
    raw = p.encode(value)
    assert len(raw) == p.width and all(b < 0x80 for b in raw)
    got = p.decode(raw)
    assert (got.rstrip() if isinstance(got, str) else got) == value


def test_values_clamped_and_nibbles():
    p = pr.RIG["delay.time"]
    assert p.encode(400) == bytes([0, 1, 9, 0])          # 0x190 as nibbles
    assert p.decode(p.encode(99999)) == p.hi
    assert pr.SYSTEM["midi.device_id"].encode(17) == b"\x10"  # shown 17 = stored 0x10


def test_block_layout_known_points():
    assert pr.RIG["sim.preset_cab_type"].offset == pr.to_linear(0x0000180C)
    assert pr.SYSTEM["midi.rx_cc_delay"].offset == pr.to_linear(0x0000040E)
    assert pr.rig_base(0) == pr.to_linear(0x10010000)
    assert pr.ir_slot_base(31) == pr.to_linear(0x605F0000)


def test_spec_refers_to_real_params_and_ranges():
    for pages, params in ((editor_spec.RIG_PAGES, pr.RIG), (editor_spec.SYSTEM_PAGES, pr.SYSTEM)):
        for _, groups in pages:
            for _, controls in groups:
                for kind, pid, _, extra in controls:
                    p = params[pid]
                    if kind == "choice" and pid not in ("sim.user_ir_a_type", "sim.user_ir_b_type"):
                        vals = [v for v, _ in extra]
                        assert min(vals) == p.lo and max(vals) == p.hi, pid
                        assert len(set(vals)) == len(vals), pid
                    if kind == "switch":
                        assert (p.lo, p.hi) == (0, 1), pid


# --------------------------------------------------------------- session
def _pair():
    unit = device.FakeUnit()
    s = device.Session(unit.receive)

    def pump(limit=5.0):
        t = time.monotonic()
        while time.monotonic() - t < limit:
            while unit.outbox:
                s.feed(unit.outbox.popleft())
            s.tick()
            if not s.busy and not s._out:
                return
            time.sleep(0.002)
        raise AssertionError("session stuck")
    return unit, s, pump


def test_connect_reads_names_and_enters_editor_mode():
    unit, s, pump = _pair()
    states = []
    s.on_state = lambda st, why: states.append(st)
    s.connect()
    pump()
    assert states == ["connecting", "ready"] and unit.editor_mode
    assert s.rig_names[0] == "CLEAN PLEXI" and s.ir_names[0].startswith("Greenback")
    assert s.version.startswith("3.00")


def test_edit_select_and_write_rig():
    unit, s, pump = _pair()
    s.connect()
    pump()
    s.select_rig(4)
    s.read_area("rig")
    pump()
    assert s.value(pr.RIG["com.name"]).strip() == "AMBIENT"
    s.set(pr.RIG["delay.time"], 1234)
    s.set(pr.RIG["sim.preset_cab_type"], 21)
    pump()
    s.write_rig(8, "MY RIG")
    pump()
    assert s.rig_names[8] == "MY RIG"
    base = pr.rig_base(8)
    p = pr.RIG["delay.time"]
    assert p.decode(bytes(unit.mem[base + p.offset + i] for i in range(4))) == 1234
    s.disconnect()
    assert not unit.editor_mode


def test_no_reply_fails_cleanly():
    s = device.Session(lambda m: None)
    states = []
    s.on_state = lambda st, why: states.append((st, why))
    device.TIMEOUT, old = 0.05, device.TIMEOUT
    try:
        s.connect()
        t = time.monotonic()
        while s.state == "connecting" and time.monotonic() - t < 2:
            s.tick()
            time.sleep(0.01)
    finally:
        device.TIMEOUT = old
    assert s.state == "failed" and "No reply" in states[-1][1]


# ------------------------------------------------------------ IR sources
def _wav(ms=100, rate=48000):
    n = int(rate * ms / 1000)
    t = np.arange(n) / rate
    s = (0.5 * np.exp(-t * 30) * np.sin(2 * np.pi * 900 * t) * 32767).astype("<i2").tobytes()
    fmt = struct.pack("<HHIIHH", 1, 1, rate, rate * 2, 2, 16)
    body = b"WAVEfmt " + struct.pack("<I", 16) + fmt + b"data" + struct.pack("<I", len(s)) + s
    return b"RIFF" + struct.pack("<I", len(body)) + body


def test_bundled_catalog_is_valid():
    cat = json.loads(irsources.BUNDLED.read_text(encoding="utf-8"))
    assert cat["packs"]
    for p in cat["packs"]:
        assert p["url"].startswith(("https://", "http://")) and p["instrument"] in ("guitar", "bass", "both")
    assert irsources.packs_for(cat, "bass") and irsources.packs_for(cat, "guitar")


def test_import_archive_is_safe(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    lib = tmp_path / "lib"
    lib.mkdir()
    z = tmp_path / "pack.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("Pack/SM57 Cap.wav", _wav())
        f.writestr("../../escape.wav", _wav())
        f.writestr("__MACOSX/Pack/._SM57 Cap.wav", b"junk")
        f.writestr("Pack/notes.txt", "hi")
        f.writestr("Pack/bad.wav", b"RIFF0000WAVE")
    got, skipped = irsources.import_archive(z, lib, "God's Cab")
    names = sorted(p.name for p in got)
    assert names == ["Gods Cab - SM57 Cap.wav", "Gods Cab - escape.wav"]
    assert all(p.parent == lib for p in got)
    assert len(skipped) == 1 and "bad.wav" in skipped[0]
    assert not (tmp_path / "escape.wav").exists()


def test_tone_from_api_tolerates_missing_fields():
    t = irsources.Tone.from_api({"id": 7, "title": "Cab", "user": {"username": "x"}, "irs_count": 3})
    assert (t.id, t.creator, t.irs, t.license) == (7, "x", 3, "t3k")
    assert irsources._items({"data": [1]}) == [1] and irsources._items([2]) == [2]
