"""Impulse-response files: read, check against what the unit accepts,
analyse, and write trimmed/cleaned copies. Pure Python + numpy."""
from __future__ import annotations

import shutil
import struct
from dataclasses import dataclass
from pathlib import Path

import numpy as np

# What BOSS lists for WAZA Tube Amp Expander IRs.
OK_RATES = (44100, 48000, 96000)
OK_FORMATS = ("PCM 16-bit", "PCM 24-bit", "Float 32-bit")
MAX_MS = 500


class WavError(Exception):
    pass


@dataclass
class IRInfo:
    path: Path
    rate: int
    channels: int
    fmt: str          # e.g. "PCM 24-bit"
    frames: int
    samples: np.ndarray  # shape (frames, channels), float64 in -1..1

    @property
    def ms(self) -> float:
        return 1000.0 * self.frames / self.rate

    def problems(self) -> list[str]:
        out = []
        if self.rate not in OK_RATES:
            out.append(f"{self.rate} Hz isn't supported (use 44.1, 48 or 96 kHz)")
        if self.fmt not in OK_FORMATS:
            out.append(f"{self.fmt} isn't supported (use 16/24-bit or 32-bit float)")
        if self.channels > 2:
            out.append(f"{self.channels} channels (mono or stereo only)")
        if self.ms > MAX_MS + 0.5:
            out.append(f"{self.ms:.0f} ms long; the unit uses up to {MAX_MS} ms")
        if self.frames == 0 or not np.any(self.samples):
            out.append("file is silent")
        return out


def read_wav(path: str | Path) -> IRInfo:
    path = Path(path)
    data = path.read_bytes()
    if len(data) < 12 or data[:4] not in (b"RIFF", b"RF64") or data[8:12] != b"WAVE":
        raise WavError("not a WAV file")
    pos, fmt, raw = 12, None, None
    while pos + 8 <= len(data):
        cid = data[pos:pos + 4]
        size = struct.unpack_from("<I", data, pos + 4)[0]
        body = data[pos + 8:pos + 8 + size]
        if cid == b"fmt ":
            fmt = body
        elif cid == b"data":
            raw = body
        pos += 8 + size + (size & 1)
    if fmt is None or raw is None:
        raise WavError("missing fmt or data chunk")
    tag, ch, rate, _, align, bits = struct.unpack_from("<HHIIHH", fmt)
    if tag == 0xFFFE and len(fmt) >= 26:  # WAVE_FORMAT_EXTENSIBLE
        tag = struct.unpack_from("<H", fmt, 24)[0]
    width = bits // 8
    if ch == 0 or width == 0:
        raise WavError("bad format header")
    n = len(raw) // (width * ch)
    raw = raw[:n * width * ch]
    if tag == 1 and bits == 16:
        s = np.frombuffer(raw, "<i2").astype(np.float64) / 32768.0
        name = "PCM 16-bit"
    elif tag == 1 and bits == 24:
        b = np.frombuffer(raw, np.uint8).reshape(-1, 3).astype(np.int32)
        v = b[:, 0] | (b[:, 1] << 8) | (b[:, 2] << 16)
        v = np.where(v & 0x800000, v - 0x1000000, v)
        s = v.astype(np.float64) / 8388608.0
        name = "PCM 24-bit"
    elif tag == 1 and bits == 32:
        s = np.frombuffer(raw, "<i4").astype(np.float64) / 2147483648.0
        name = "PCM 32-bit"
    elif tag == 1 and bits == 8:
        s = (np.frombuffer(raw, np.uint8).astype(np.float64) - 128) / 128.0
        name = "PCM 8-bit"
    elif tag == 3 and bits == 32:
        s = np.frombuffer(raw, "<f4").astype(np.float64)
        name = "Float 32-bit"
    elif tag == 3 and bits == 64:
        s = np.frombuffer(raw, "<f8").astype(np.float64)
        name = "Float 64-bit"
    else:
        raise WavError(f"unsupported encoding (format {tag}, {bits}-bit)")
    return IRInfo(path, rate, ch, name, n, s.reshape(n, ch))


def write_wav24(path: str | Path, samples: np.ndarray, rate: int) -> None:
    """Write 24-bit PCM, mono or stereo."""
    samples = np.atleast_2d(samples.T).T if samples.ndim == 1 else samples
    ch = samples.shape[1]
    v = np.clip(np.round(samples * 8388607.0), -8388608, 8388607).astype(np.int32)
    b = np.empty((v.size, 3), np.uint8)
    flat = v.reshape(-1)
    b[:, 0] = flat & 0xFF
    b[:, 1] = (flat >> 8) & 0xFF
    b[:, 2] = (flat >> 16) & 0xFF
    raw = b.tobytes()
    fmt = struct.pack("<HHIIHH", 1, ch, rate, rate * ch * 3, ch * 3, 24)
    out = b"WAVE" + b"fmt " + struct.pack("<I", 16) + fmt + b"data" + \
        struct.pack("<I", len(raw)) + raw + (b"\0" if len(raw) & 1 else b"")
    Path(path).write_bytes(b"RIFF" + struct.pack("<I", len(out)) + out)


def prepare(info: IRInfo, max_ms: int = MAX_MS, mono: bool = False,
            normalize: bool = True, fade_ms: float = 5.0) -> np.ndarray:
    """Trim to max_ms with a short fade-out, optionally fold to mono and
    normalise the peak to -0.5 dBFS. Returns the new sample array."""
    s = info.samples.copy()
    keep = min(len(s), int(info.rate * max_ms / 1000))
    s = s[:keep]
    fade = min(keep, int(info.rate * fade_ms / 1000))
    if fade and keep < info.frames:
        s[-fade:] *= np.linspace(1, 0, fade)[:, None]
    if mono and s.shape[1] > 1:
        s = s.mean(axis=1, keepdims=True)
    if normalize:
        peak = np.max(np.abs(s))
        if peak > 0:
            s *= 10 ** (-0.5 / 20) / peak
    return s


def response(info: IRInfo, points: int = 256) -> tuple[np.ndarray, np.ndarray]:
    """Magnitude response (dB, 0 dB at max) on a log frequency axis
    from 20 Hz to 20 kHz, lightly smoothed (1/6 octave)."""
    x = info.samples[:, 0]
    nfft = 1 << max(12, int(np.ceil(np.log2(max(len(x), 2)))))
    mag = np.abs(np.fft.rfft(x, nfft))
    freqs = np.fft.rfftfreq(nfft, 1 / info.rate)
    top = min(20000, info.rate / 2 * 0.98)
    f = np.geomspace(20, top, points)
    out = np.empty(points)
    k = 2 ** (1 / 12)
    for i, fc in enumerate(f):
        sel = (freqs >= fc / k) & (freqs <= fc * k)
        out[i] = np.mean(mag[sel]) if np.any(sel) else np.interp(fc, freqs, mag)
    db = 20 * np.log10(np.maximum(out, 1e-12))
    return f, db - db.max()


def import_file(src: str | Path, library: Path) -> Path:
    """Copy a WAV into the library folder, keeping its name unique."""
    src = Path(src)
    read_wav(src)  # validate it parses
    dest = library / src.name
    i = 2
    while dest.exists():
        dest = library / f"{src.stem} ({i}){src.suffix}"
        i += 1
    shutil.copy2(src, dest)
    return dest
