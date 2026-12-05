"""Helpers for reverse-engineering the editor's traffic.

Roland/BOSS editors talk to their hardware with Roland "DT1" (data set) and
"RQ1" (data request) System Exclusive messages:

    F0 41 <dev> <model id ...> 12 <addr x4> <data ...> <checksum> F7   (DT1)
    F0 41 <dev> <model id ...> 11 <addr x4> <size x4>   <checksum> F7  (RQ1)

The model ID length differs between products and isn't published for the
Tube Amp Expander, so `parse_roland` finds it by testing which split gives a
valid checksum. Once the model ID is known it's stored and reused.
"""
from __future__ import annotations

from dataclasses import dataclass

DT1, RQ1 = 0x12, 0x11
IDENTITY_REQUEST = bytes([0xF0, 0x7E, 0x7F, 0x06, 0x01, 0xF7])


def checksum(body: bytes) -> int:
    return (128 - sum(body) % 128) % 128


@dataclass
class RolandMsg:
    device: int
    model: bytes
    command: int
    address: bytes
    payload: bytes  # data for DT1, size for RQ1

    @property
    def kind(self) -> str:
        return {DT1: "DT1", RQ1: "RQ1"}.get(self.command, f"{self.command:02X}")

    @property
    def addr_hex(self) -> str:
        return " ".join(f"{b:02X}" for b in self.address)

    @property
    def size(self) -> int:
        if self.command == RQ1 and len(self.payload) == 4:
            p = self.payload
            return (p[0] << 21) | (p[1] << 14) | (p[2] << 7) | p[3]
        return len(self.payload)


def parse_roland(msg: bytes, model_len: int | None = None) -> RolandMsg | None:
    """Decode a Roland DT1/RQ1 message; None if it isn't one."""
    if len(msg) < 12 or msg[0] != 0xF0 or msg[-1] != 0xF7 or msg[1] != 0x41:
        return None
    lens = [model_len] if model_len else [4, 3, 2, 1, 5]
    for ml in lens:
        ci = 3 + ml
        if ci + 6 > len(msg) - 1:
            continue
        cmd = msg[ci]
        if cmd not in (DT1, RQ1):
            continue
        body = msg[ci + 1:-2]
        if len(body) < 5 or checksum(body) != msg[-2]:
            continue
        return RolandMsg(msg[2], bytes(msg[3:ci]), cmd, bytes(body[:4]), bytes(body[4:]))
    return None


def build(device: int, model: bytes, command: int, address: bytes, payload: bytes) -> bytes:
    body = bytes(address) + bytes(payload)
    return bytes([0xF0, 0x41, device]) + bytes(model) + bytes([command]) + body + \
        bytes([checksum(body), 0xF7])


def split_sysex(stream: bytes) -> list[bytes]:
    """Split a byte stream (e.g. a .syx file) into F0..F7 messages."""
    out, cur = [], None
    for b in stream:
        if b == 0xF0:
            cur = bytearray([b])
        elif cur is not None:
            cur.append(b)
            if b == 0xF7:
                out.append(bytes(cur))
                cur = None
    return out


def describe(msg: bytes) -> str:
    if msg[:2] == b"\xF0\x7E" and len(msg) >= 15 and msg[3:5] == b"\x06\x02":
        man = msg[5]
        fam = msg[6:8].hex(" ").upper()
        mem = msg[8:10].hex(" ").upper()
        ver = msg[10:14].hex(" ").upper()
        return f"Identity reply: maker {man:02X}, family {fam}, model {mem}, version {ver}"
    r = parse_roland(msg)
    if r:
        tail = (f"{r.size} bytes" if r.command == RQ1
                else r.payload[:16].hex(" ").upper() + (" …" if len(r.payload) > 16 else ""))
        return f"Roland {r.kind} model {r.model.hex(' ').upper()} @ {r.addr_hex}: {tail}"
    return "SysEx " + msg[:24].hex(" ").upper() + (" …" if len(msg) > 24 else "")
