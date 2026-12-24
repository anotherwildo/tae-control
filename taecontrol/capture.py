"""Decode a USB capture of the official editor talking to the unit.

    python3 -m taecontrol.capture editor-capture.pcapng [-o report.txt]

Reads Wireshark captures made with USBPcap on Windows (.pcapng or .pcap),
or usbmon on Linux. Pulls the MIDI bytes out of the USB packets, splits them
into SysEx messages, decodes Roland DT1/RQ1 messages and writes:

  * a readable report of every message, in order, with direction;
  * a summary of every address the editor wrote to, with the values seen;
  * <name>-to-device.syx and <name>-from-device.syx with the raw messages.
"""
from __future__ import annotations

import argparse
import struct
import sys
from collections import OrderedDict
from dataclasses import dataclass
from pathlib import Path

from .sysex import DT1, RQ1, describe, parse_roland, split_sysex

LINK_USBPCAP = 249
LINK_USBMON = (189, 220)


@dataclass
class UsbChunk:
    t: float
    to_device: bool
    endpoint: int
    data: bytes


# ---------------------------------------------------------------- pcap files
def _packets(raw: bytes):
    """Yield (linktype, timestamp, packet bytes) from pcap or pcapng."""
    magic = raw[:4]
    if magic in (b"\xd4\xc3\xb2\xa1", b"\xa1\xb2\xc3\xd4", b"\x4d\x3c\xb2\xa1"):
        e = "<" if magic in (b"\xd4\xc3\xb2\xa1", b"\x4d\x3c\xb2\xa1") else ">"
        nano = magic == b"\x4d\x3c\xb2\xa1"
        link = struct.unpack_from(e + "I", raw, 20)[0]
        pos = 24
        while pos + 16 <= len(raw):
            sec, frac, incl, _ = struct.unpack_from(e + "IIII", raw, pos)
            yield link, sec + frac / (1e9 if nano else 1e6), raw[pos + 16:pos + 16 + incl]
            pos += 16 + incl
        return
    if magic != b"\x0a\x0d\x0d\x0a":
        raise ValueError("not a pcap or pcapng file")
    pos, e, links = 0, "<", []
    while pos + 12 <= len(raw):
        btype = struct.unpack_from("<I", raw, pos)[0]
        if btype == 0x0A0D0D0A:
            e = "<" if raw[pos + 8:pos + 12] == b"\x4d\x3c\x2b\x1a" else ">"
            links = []
        btype, blen = struct.unpack_from(e + "II", raw, pos)
        if blen < 12:
            break
        body = raw[pos + 8:pos + blen - 4]
        if btype == 1:  # interface description
            links.append(struct.unpack_from(e + "H", body, 0)[0])
        elif btype == 6:  # enhanced packet
            iface, hi, lo, cap, _ = struct.unpack_from(e + "IIIII", body, 0)
            ts = ((hi << 32) | lo) / 1e6
            link = links[iface] if iface < len(links) else LINK_USBPCAP
            yield link, ts, body[20:20 + cap]
        elif btype == 3:  # simple packet
            yield (links[0] if links else LINK_USBPCAP), 0.0, body[4:]
        pos += blen


def usb_chunks(path: str | Path) -> list[UsbChunk]:
    out = []
    for link, ts, pkt in _packets(Path(path).read_bytes()):
        if link == LINK_USBPCAP and len(pkt) >= 27:
            hlen = struct.unpack_from("<H", pkt, 0)[0]
            info = pkt[16]
            endpoint, transfer = pkt[21], pkt[22]
            if transfer not in (1, 3):  # interrupt or bulk
                continue
            data = pkt[hlen:]
            to_dev = not (info & 1)
            if data:
                out.append(UsbChunk(ts, to_dev, endpoint, data))
        elif link in LINK_USBMON and len(pkt) >= 48:
            hdr = 64 if link == 220 else 48
            ev_type, xfer, ep = chr(pkt[8]), pkt[9], pkt[10]
            if xfer not in (1, 3):
                continue
            data = pkt[hdr:]
            to_dev = not (ep & 0x80)
            # Host->device data is in the Submit; device->host in the Complete.
            if data and ((to_dev and ev_type == "S") or (not to_dev and ev_type == "C")):
                out.append(UsbChunk(ts, to_dev, ep, data))
    return out


# --------------------------------------------------------- USB-MIDI framing
_CIN_LEN = {0x2: 2, 0x3: 3, 0x4: 3, 0x5: 1, 0x6: 2, 0x7: 3, 0x8: 3, 0x9: 3,
            0xA: 3, 0xB: 3, 0xC: 2, 0xD: 2, 0xE: 3, 0xF: 1}


def _looks_usb_midi(data: bytes) -> bool:
    if len(data) % 4 or not data:
        return False
    for i in range(0, len(data), 4):
        cin = data[i] & 0x0F
        if data[i:i + 4] == b"\0\0\0\0":
            continue
        if cin not in _CIN_LEN:
            return False
        if cin == 0x4 and data[i + 1] & 0x80 and data[i + 1] != 0xF0:
            return False
    return True


def midi_bytes(data: bytes) -> bytes:
    """Unwrap USB-MIDI 4-byte event packets; pass through raw MIDI."""
    if not _looks_usb_midi(data):
        return data
    out = bytearray()
    for i in range(0, len(data), 4):
        cin = data[i] & 0x0F
        if data[i:i + 4] == b"\0\0\0\0":
            continue
        out += data[i + 1:i + 1 + _CIN_LEN.get(cin, 0)]
    return bytes(out)


def messages(chunks: list[UsbChunk]):
    """Yield (time, to_device, sysex message) in capture order, reassembling
    messages that span several USB packets."""
    pending = {True: bytearray(), False: bytearray()}
    for c in chunks:
        buf = pending[c.to_device]
        for b in midi_bytes(c.data):
            if b == 0xF0:
                buf.clear()
                buf.append(b)
            elif buf:
                if b & 0x80 and b != 0xF7 and b < 0xF8:
                    buf.clear()  # interrupted by another status byte
                    continue
                if b >= 0xF8:
                    continue  # realtime bytes may appear anywhere
                buf.append(b)
                if b == 0xF7:
                    yield c.t, c.to_device, bytes(buf)
                    buf.clear()


# ------------------------------------------------------------------ report
def report(path: str | Path) -> tuple[str, list, list]:
    chunks = usb_chunks(path)
    msgs = list(messages(chunks))
    lines = [f"Capture: {path}", f"USB packets with data: {len(chunks)}",
             f"SysEx messages: {len(msgs)} "
             f"({sum(1 for m in msgs if m[1])} to device, "
             f"{sum(1 for m in msgs if not m[1])} from device)", ""]
    models = {}
    writes: "OrderedDict[str, list[str]]" = OrderedDict()
    t0 = msgs[0][0] if msgs else 0
    for t, to_dev, m in msgs:
        arrow = "PC → TAE" if to_dev else "TAE → PC"
        lines.append(f"{t - t0:9.3f}s  {arrow}  {describe(m)}")
        r = parse_roland(m)
        if r:
            models[r.model.hex(" ").upper()] = models.get(r.model.hex(" ").upper(), 0) + 1
            if r.command == DT1:
                key = r.addr_hex
                writes.setdefault(key, [])
                val = r.payload.hex(" ").upper()
                if not writes[key] or writes[key][-1] != val:
                    writes[key].append(val)
    lines += ["", "Roland model IDs seen: " +
              (", ".join(f"{k} ({v}×)" for k, v in models.items()) or "none")]
    lines += ["", "Addresses written (DT1), with each distinct value in order:"]
    for addr, vals in writes.items():
        shown = vals if len(vals) <= 8 else vals[:4] + ["…"] + vals[-3:]
        lines.append(f"  {addr}  ({len(vals)} values)  " + " | ".join(
            v if len(v) <= 40 else v[:40] + "…" for v in shown))
    rq = [(r.addr_hex, r.size) for _, d, m in msgs if d and (r := parse_roland(m)) and r.command == RQ1]
    if rq:
        lines += ["", "Addresses the editor read (RQ1):"]
        seen = set()
        for a, s in rq:
            if (a, s) not in seen:
                seen.add((a, s))
                lines.append(f"  {a}  size {s}")
    to_dev = [m for _, d, m in msgs if d]
    from_dev = [m for _, d, m in msgs if not d]
    return "\n".join(lines) + "\n", to_dev, from_dev


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("capture", help=".pcapng or .pcap from USBPcap/Wireshark")
    ap.add_argument("-o", "--out", help="report file (default: <capture>-report.txt)")
    a = ap.parse_args(argv)
    src = Path(a.capture)
    text, to_dev, from_dev = report(src)
    out = Path(a.out) if a.out else src.with_name(src.stem + "-report.txt")
    out.write_text(text, encoding="utf-8")
    src.with_name(src.stem + "-to-device.syx").write_bytes(b"".join(to_dev))
    src.with_name(src.stem + "-from-device.syx").write_bytes(b"".join(from_dev))
    print(text if len(text) < 4000 else text[:4000] + "\n… (see report file)")
    print(f"Report: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())


__all__ = ["report", "usb_chunks", "messages", "midi_bytes", "split_sysex"]
