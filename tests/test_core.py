import struct

import numpy as np
import pytest

from taecontrol import capture, irlib, sysex
from taecontrol.model import Preset, Settings


# ------------------------------------------------------------------ sysex
MODEL = bytes([0x00, 0x00, 0x00, 0x6A])  # made-up 4-byte model ID


def test_roland_roundtrip_and_model_length_detection():
    m = sysex.build(0x10, MODEL, sysex.DT1, b"\x10\x00\x01\x20", b"\x05\x7F")
    r = sysex.parse_roland(m)
    assert r and r.kind == "DT1" and r.model == MODEL
    assert r.addr_hex == "10 00 01 20" and r.payload == b"\x05\x7F"
    q = sysex.parse_roland(sysex.build(0x10, b"\x00\x6A", sysex.RQ1,
                                       b"\x10\x00\x00\x00", b"\x00\x00\x01\x00"))
    assert q.kind == "RQ1" and q.model == b"\x00\x6A" and q.size == 128


def test_bad_checksum_rejected():
    m = bytearray(sysex.build(0x10, MODEL, sysex.DT1, b"\x10\x00\x00\x00", b"\x01"))
    m[-2] ^= 1
    assert sysex.parse_roland(bytes(m)) is None


def test_identity_reply_described():
    reply = bytes([0xF0, 0x7E, 0x10, 0x06, 0x02, 0x41, 0x6A, 0x03, 0, 0, 0, 1, 0, 0, 0xF7])
    assert "Identity reply" in sysex.describe(reply)


# -------------------------------------------------------------------- WAV
def _sine(rate=48000, ms=300, ch=1):
    n = int(rate * ms / 1000)
    t = np.arange(n) / rate
    s = 0.5 * np.exp(-t * 30) * np.sin(2 * np.pi * 1000 * t)
    return np.repeat(s[:, None], ch, axis=1)


def _write(path, s, rate, kind):
    ch = s.shape[1]
    if kind == "f32":
        raw, tag, bits = s.astype("<f4").tobytes(), 3, 32
    else:
        raw, tag, bits = (s * 32767).astype("<i2").tobytes(), 1, 16
    fmt = struct.pack("<HHIIHH", tag, ch, rate, rate * ch * bits // 8, ch * bits // 8, bits)
    body = b"WAVEfmt " + struct.pack("<I", 16) + fmt + b"data" + struct.pack("<I", len(raw)) + raw
    path.write_bytes(b"RIFF" + struct.pack("<I", len(body)) + body)


@pytest.mark.parametrize("kind", ["f32", "i16"])
def test_read_formats(tmp_path, kind):
    p = tmp_path / "ir.wav"
    _write(p, _sine(ch=2), 48000, kind)
    info = irlib.read_wav(p)
    assert info.channels == 2 and info.rate == 48000 and round(info.ms) == 300
    assert not info.problems()
    assert np.allclose(info.samples, _sine(ch=2), atol=1e-3)


def test_problems_and_prepare(tmp_path):
    p = tmp_path / "long.wav"
    _write(p, _sine(rate=22050, ms=900, ch=2), 22050, "i16")
    info = irlib.read_wav(p)
    probs = " ".join(info.problems())
    assert "22050" in probs and "900 ms" in probs
    s = irlib.prepare(info, 500, mono=True)
    assert s.shape == (int(22050 * 0.5), 1)
    assert abs(np.max(np.abs(s)) - 10 ** (-0.5 / 20)) < 1e-6
    out = tmp_path / "out.wav"
    irlib.write_wav24(out, s, 22050)
    back = irlib.read_wav(out)
    assert back.fmt == "PCM 24-bit" and back.frames == s.shape[0]
    assert np.allclose(back.samples, s, atol=1e-6)


def test_response_peak_near_1k(tmp_path):
    p = tmp_path / "ir.wav"
    _write(p, _sine(ms=500), 48000, "f32")
    f, db = irlib.response(irlib.read_wav(p))
    assert 800 < f[np.argmax(db)] < 1250


# ---------------------------------------------------------------- capture
def _usb_midi(msg: bytes) -> bytes:
    out = bytearray()
    i = 0
    while len(msg) - i > 3:
        out += bytes([0x04]) + msg[i:i + 3]
        i += 3
    rest = msg[i:]
    out += bytes([{1: 0x05, 2: 0x06, 3: 0x07}[len(rest)]]) + rest + b"\0" * (3 - len(rest))
    return bytes(out)


def _usbpcap(data: bytes, to_device: bool, ep: int) -> bytes:
    hdr = struct.pack("<HQIHBHHBBI", 27, 1, 0, 9, 0 if to_device else 1, 1, 5, ep, 3, len(data))
    return hdr + data


def _pcapng(packets) -> bytes:
    def block(t, body):
        body += b"\0" * (-len(body) % 4)
        n = len(body) + 12
        return struct.pack("<II", t, n) + body + struct.pack("<I", n)
    out = block(0x0A0D0D0A, struct.pack("<IHHq", 0x1A2B3C4D, 1, 0, -1))
    out += block(1, struct.pack("<HHI", 249, 0, 65535))
    for i, p in enumerate(packets):
        out += block(6, struct.pack("<IIIII", 0, 0, i * 1000, len(p), len(p)) + p)
    return out


def test_decode_usbpcap_capture(tmp_path):
    w1 = sysex.build(0x10, MODEL, sysex.DT1, b"\x10\x00\x02\x05", b"\x01")
    w2 = sysex.build(0x10, MODEL, sysex.DT1, b"\x10\x00\x02\x05", b"\x00")
    rq = sysex.build(0x10, MODEL, sysex.RQ1, b"\x10\x00\x00\x00", b"\x00\x00\x00\x40")
    reply = sysex.build(0x10, MODEL, sysex.DT1, b"\x10\x00\x00\x00", bytes(range(20)))
    framed = _usb_midi(w1)
    pkts = [
        _usbpcap(framed[:8], True, 0x02),   # message split across two USB packets
        _usbpcap(framed[8:], True, 0x02),
        _usbpcap(_usb_midi(w2), True, 0x02),
        _usbpcap(_usb_midi(rq), True, 0x02),
        _usbpcap(_usb_midi(reply), False, 0x81),
    ]
    f = tmp_path / "cap.pcapng"
    f.write_bytes(_pcapng(pkts))
    text, to_dev, from_dev = capture.report(f)
    assert to_dev == [w1, w2, rq] and from_dev == [reply]
    assert "00 00 00 6A" in text
    assert "10 00 02 05  (2 values)  01 | 00" in text
    assert "size 64" in text


# --------------------------------------------------------------- settings
def test_settings_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    s = Settings()
    s.cc["delay"] = 21
    s.presets.append(Preset("Verse", 2, {"delay": True, "reverb": False}, 96, "song A"))
    s.slots["3"] = "greenback.wav"
    s.save()
    t = Settings.load()
    assert t.cc["delay"] == 21 and t.presets[0] == s.presets[0] and t.slots == {"3": "greenback.wav"}
