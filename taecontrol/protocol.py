"""The Tube Amp Expander's editor protocol.

The unit is edited like other Roland/BOSS gear: a memory map read with RQ1
(data request) and written with DT1 (data set) System Exclusive messages.

    DT1: F0 41 <dev> 00 00 00 59 12 <addr x4> <data ...>  <sum> F7
    RQ1: F0 41 <dev> 00 00 00 59 11 <addr x4> <size x4>   <sum> F7

Addresses and sizes are four 7-bit bytes. Before editing, the editor checks
the unit's communication level (7F 00 00 00 must read 2) and switches the
unit into editor mode (7F 00 00 01 = 1). The rig being played lives at
10 00 00 00; the ten stored rigs at 10 01 00 00 … 10 0A 00 00.
"""
from __future__ import annotations

from dataclasses import dataclass

from . import tae_params as P
from .sysex import DT1, RQ1, build, checksum

MODEL = bytes([0x00, 0x00, 0x00, 0x59])
DEFAULT_DEVICE = 0x10
COMM_LEVEL = 2

CMD_COMM_LEVEL = 0x7F000000
CMD_EDITOR_MODE = 0x7F000001
CMD_COMM_REVISION = 0x7F000003
CMD_RIG_SELECT = 0x7F000100
CMD_RIG_WRITE = 0x7F000104
CMD_VERSION = 0x7F000010
NUM_RIGS = 10
NUM_IR_SLOTS = 32
IR_NAME_LEN = 32


def ir_slot_base(slot: int) -> int:
    """Linear address of user IR slot 0-31 (its 32-character name comes first)."""
    return to_linear(0x60400000 + 0x10000 * slot)


# ------------------------------------------------------------ addresses
def to_linear(addr7: int) -> int:
    """10 01 00 7F style address -> plain integer."""
    return (((addr7 >> 24) & 0x7F) << 21) | (((addr7 >> 16) & 0x7F) << 14) | \
        (((addr7 >> 8) & 0x7F) << 7) | (addr7 & 0x7F)


def to_addr7(linear: int) -> int:
    return (((linear >> 21) & 0x7F) << 24) | (((linear >> 14) & 0x7F) << 16) | \
        (((linear >> 7) & 0x7F) << 8) | (linear & 0x7F)


def add(addr7: int, n: int) -> int:
    return to_addr7(to_linear(addr7) + n)


def addr_bytes(addr7: int) -> bytes:
    return addr7.to_bytes(4, "big")


def size_bytes(n: int) -> bytes:
    return addr_bytes(to_addr7(n))


# ---------------------------------------------------------- parameters
WIDTH = {"b": 1, "n2": 2, "n4": 4, "n8": 8}


@dataclass(frozen=True)
class Param:
    area: str     # "system" or "rig"
    block: str
    key: str
    offset: int   # linear offset from the area's base
    kind: str
    lo: int
    hi: int
    vofs: int
    default: object

    @property
    def id(self) -> str:
        return f"{self.block}.{self.key}"

    @property
    def width(self) -> int:
        return WIDTH.get(self.kind) or int(self.kind[1:])

    @property
    def is_text(self) -> bool:
        return self.kind.startswith("s")

    def encode(self, value) -> bytes:
        if self.is_text:
            s = "".join(c if 32 <= ord(c) <= 126 else "?" for c in str(value))
            return s[:self.width].ljust(self.width).encode("ascii")
        v = max(self.lo, min(self.hi, int(value))) + self.vofs
        if self.kind == "b":
            return bytes([v & 0x7F])
        n = self.width
        return bytes((v >> (4 * (n - 1 - i))) & 0x0F for i in range(n))

    def decode(self, data: bytes):
        if self.is_text:
            return data[:self.width].decode("ascii", "replace")
        if self.kind == "b":
            v = data[0]
        else:
            v = 0
            for b in data[:self.width]:
                v = (v << 4) | (b & 0x0F)
        return v - self.vofs


def _build(area: str, table: dict) -> dict[str, Param]:
    out = {}
    for block, (base, rows) in table.items():
        for key, off, kind, lo, hi, vofs, init in rows:
            p = Param(area, block, key, to_linear(base) + to_linear(off),
                      kind, lo, hi, vofs, init)
            out[p.id] = p
    return out


SYSTEM = _build("system", P.SYSTEM)
RIG = _build("rig", P.PATCH)


def block_span(params: dict[str, Param], block: str) -> tuple[int, int]:
    """(linear start, length) of one block, for reading it in one RQ1."""
    ps = [p for p in params.values() if p.block == block]
    start = min(p.offset for p in ps)
    return start, max(p.offset + p.width for p in ps) - start


def rig_base(rig: int | None) -> int:
    """Linear base of a rig: None = the rig being played (edit buffer)."""
    return to_linear(P.TEMP_RIG_BASE if rig is None else P.RIG_BASES[rig])


def area_base(area: str, rig: int | None = None) -> int:
    return 0 if area == "system" else rig_base(rig)


# ------------------------------------------------------------ messages
def dt1(addr7: int, data: bytes, device: int = DEFAULT_DEVICE) -> bytes:
    return build(device, MODEL, DT1, addr_bytes(addr7), data)


def rq1(addr7: int, size: int, device: int = DEFAULT_DEVICE) -> bytes:
    return build(device, MODEL, RQ1, addr_bytes(addr7), size_bytes(size))


def set_param(p: Param, value, rig: int | None = None, device: int = DEFAULT_DEVICE) -> bytes:
    return dt1(to_addr7(area_base(p.area, rig) + p.offset), p.encode(value), device)


def read_block(params: dict[str, Param], block: str, rig: int | None = None,
               device: int = DEFAULT_DEVICE) -> bytes:
    area = next(iter(params.values())).area
    start, n = block_span(params, block)
    return rq1(to_addr7(area_base(area, rig) + start), n, device)


def editor_mode(on: bool, device: int = DEFAULT_DEVICE) -> bytes:
    return dt1(CMD_EDITOR_MODE, bytes([1 if on else 0]), device)


def select_rig(rig: int, device: int = DEFAULT_DEVICE) -> bytes:
    """Make stored rig 0-9 the one being played."""
    return dt1(CMD_RIG_SELECT, bytes([0, rig]), device)


def write_rig(rig: int, device: int = DEFAULT_DEVICE) -> bytes:
    """Store the rig being played into rig slot 0-9."""
    return dt1(CMD_RIG_WRITE, bytes([0, rig]), device)


def is_identity_reply(msg: bytes) -> bool:
    return (len(msg) >= 15 and msg[:2] == b"\xF0\x7E" and msg[3:5] == b"\x06\x02"
            and msg[5] == 0x41 and msg[6] == MODEL[-1])


def parse_dt1(msg: bytes) -> tuple[int, bytes] | None:
    """(linear address, data) of a DT1 from this model, else None."""
    n = len(MODEL)
    if len(msg) < 9 + n + 2 or msg[:2] != b"\xF0\x41" or msg[-1] != 0xF7:
        return None
    if msg[3:3 + n] != MODEL or msg[3 + n] != DT1:
        return None
    body = msg[4 + n:-2]
    if len(body) < 5 or checksum(body) != msg[-2]:
        return None
    return to_linear(int.from_bytes(body[:4], "big")), bytes(body[4:])


def parse_rq1(msg: bytes) -> tuple[int, int] | None:
    n = len(MODEL)
    if len(msg) != 4 + n + 8 + 2 or msg[:2] != b"\xF0\x41" or msg[3:3 + n] != MODEL \
            or msg[3 + n] != RQ1:
        return None
    body = msg[4 + n:-2]
    if checksum(body) != msg[-2]:
        return None
    return (to_linear(int.from_bytes(body[:4], "big")),
            to_linear(int.from_bytes(body[4:8], "big")))
