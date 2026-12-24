"""Talking to the Tube Amp Expander in editor mode.

`Session` keeps a copy of the unit's memory as it reads it, and works
without threads: the window feeds it every SysEx message that arrives
(`feed`) and calls `tick` a few times a second to send the next request
or notice a timeout. Results come back through callbacks.
"""
from __future__ import annotations

import time
from collections import deque
from typing import Callable

from . import protocol as pr
from .sysex import IDENTITY_REQUEST

TIMEOUT = 3.0        # seconds to wait for each reply
GAP = 0.02           # seconds between messages, as BOSS's editor does


class Session:
    def __init__(self, send: Callable[[bytes], None], log: Callable[[str], None] = lambda s: None):
        self._send_raw = send
        self.log = log
        self.device = pr.DEFAULT_DEVICE
        self.mem: dict[int, int] = {}        # linear address -> byte
        self.state = "offline"               # offline, connecting, ready, failed
        self.version = ""
        self.rig_names: list[str] = [""] * pr.NUM_RIGS
        self.ir_names: list[str] = [""] * pr.NUM_IR_SLOTS
        self.on_state: Callable[[str, str], None] = lambda st, why: None
        self.on_data: Callable[[int, int], None] = lambda start, n: None
        self._jobs: deque = deque()          # pending steps
        self._waiting = None                 # current step waiting for a reply
        self._deadline = 0.0
        self._last_send = 0.0
        self._out: deque = deque()           # plain writes, paced by tick

    # ------------------------------------------------------------ sending
    def _send(self, msg: bytes) -> None:
        self._send_raw(msg)
        self._last_send = time.monotonic()

    def write(self, msg: bytes) -> None:
        """Queue a DT1 that needs no reply (edits)."""
        self._out.append(msg)
        self.tick()

    # ---------------------------------------------------------- receiving
    def feed(self, msg: bytes) -> None:
        if pr.is_identity_reply(msg):
            self.device = msg[2]
            self._satisfy("identity", msg)
            return
        got = pr.parse_dt1(msg)
        if not got:
            return
        addr, data = got
        for i, b in enumerate(data):
            self.mem[addr + i] = b
        self.on_data(addr, len(data))
        self._satisfy("read", (addr, data))

    def _satisfy(self, kind: str, payload) -> None:
        w = self._waiting
        if not w or w["kind"] != kind:
            return
        if kind == "read" and not self.has(w["start"], w["n"]):
            return
        self._waiting = None
        try:
            w["done"](payload)
        except Exception as e:  # noqa: BLE001
            self._fail(f"Unexpected reply: {e}")
            return
        self.tick()

    def has(self, start: int, n: int) -> bool:
        return all((start + i) in self.mem for i in range(n))

    def read_bytes(self, start: int, n: int) -> bytes:
        return bytes(self.mem.get(start + i, 0) for i in range(n))

    # -------------------------------------------------------------- steps
    def _queue_read(self, start: int, n: int, done=lambda _: None, forget=True) -> None:
        self._jobs.append(dict(kind="read", start=start, n=n, done=done, forget=forget))

    def _queue_call(self, fn) -> None:
        self._jobs.append(dict(kind="call", fn=fn))

    def tick(self) -> None:
        now = time.monotonic()
        if self._waiting and now > self._deadline:
            what = self._waiting.get("what", "the unit")
            self._fail(f"No reply from {what}. Check the USB cable and that the "
                       "unit is switched on, then reconnect.")
            return
        if now - self._last_send < GAP:
            return
        if self._out and not self._waiting:
            self._send(self._out.popleft())
            return
        while self._jobs and not self._waiting:
            job = self._jobs.popleft()
            if job["kind"] == "call":
                job["fn"]()
                continue
            if job["kind"] == "identity":
                self._send(IDENTITY_REQUEST)
            else:
                if job["forget"]:
                    for i in range(job["n"]):
                        self.mem.pop(job["start"] + i, None)
                self._send(pr.rq1(pr.to_addr7(job["start"]), job["n"], self.device))
            job["what"] = job.get("what", "the unit")
            self._waiting = job
            self._deadline = time.monotonic() + TIMEOUT
            return

    def _fail(self, why: str) -> None:
        self._jobs.clear()
        self._out.clear()
        self._waiting = None
        self.state = "failed"
        self.log(why)
        self.on_state(self.state, why)

    @property
    def busy(self) -> bool:
        return bool(self._jobs or self._waiting)

    # ------------------------------------------------------------ actions
    def connect(self) -> None:
        """Identify the unit, check the protocol level and enter editor mode."""
        self._jobs.clear()
        self._waiting = None
        self.mem.clear()
        self.state = "connecting"
        self.on_state(self.state, "")

        def got_identity(msg):
            self.log(f"Found a Tube Amp Expander (device ID {msg[2]:02X})")

        def got_level(_):
            lvl = self.mem.get(pr.to_linear(pr.CMD_COMM_LEVEL))
            if lvl != pr.COMM_LEVEL:
                raise ValueError(
                    f"the unit speaks editor protocol level {lvl}, TAE Control knows "
                    f"level {pr.COMM_LEVEL}. Update the unit to system program 3.00.")
            self._send(pr.editor_mode(True, self.device))

        self._jobs.append(dict(kind="identity", done=got_identity,
                               what="the unit (is it a WAZA Tube Amp Expander?)"))
        self._queue_read(pr.to_linear(pr.CMD_COMM_LEVEL), 1, got_level)
        self._queue_read(pr.to_linear(pr.CMD_VERSION), 8, self._got_version)
        self.read_rig_names()
        self.read_ir_names()
        self._queue_call(self._ready)
        self.tick()

    def _got_version(self, _):
        raw = self.read_bytes(pr.to_linear(pr.CMD_VERSION), 8)
        v, b = raw[:4].decode("ascii", "replace").strip(), raw[4:].decode("ascii", "replace").strip()
        self.version = f"{v} (build {b})" if b else v

    def _ready(self):
        self.state = "ready"
        self.on_state(self.state, "")

    def disconnect(self) -> None:
        if self.state == "ready":
            try:
                self._send(pr.editor_mode(False, self.device))
            except Exception:  # noqa: BLE001
                pass           # already unplugged
        self._jobs.clear()
        self._out.clear()
        self._waiting = None
        self.state = "offline"
        self.on_state(self.state, "")

    def read_rig_names(self, done=None) -> None:
        p = pr.RIG["com.name"]
        for r in range(pr.NUM_RIGS):
            start = pr.rig_base(r) + p.offset

            def got(_, r=r, start=start):
                self.rig_names[r] = p.decode(self.read_bytes(start, p.width)).rstrip()
            self._queue_read(start, p.width, got)
        if done:
            self._queue_call(done)
        self.tick()

    def read_ir_names(self, done=None) -> None:
        for n in range(pr.NUM_IR_SLOTS):
            start = pr.ir_slot_base(n)

            def got(_, n=n, start=start):
                raw = self.read_bytes(start, pr.IR_NAME_LEN)
                self.ir_names[n] = raw.decode("ascii", "replace").strip()
            self._queue_read(start, pr.IR_NAME_LEN, got)
        if done:
            self._queue_call(done)
        self.tick()

    def read_area(self, area: str, rig: int | None = None, done=None) -> None:
        params = pr.SYSTEM if area == "system" else pr.RIG
        base = pr.area_base(area, rig)
        for block in dict.fromkeys(p.block for p in params.values()):
            start, n = pr.block_span(params, block)
            self._queue_read(base + start, n)
        if done:
            self._queue_call(done)
        self.tick()

    def value(self, p: pr.Param, rig: int | None = None):
        start = pr.area_base(p.area, rig) + p.offset
        if not self.has(start, p.width):
            return None
        return p.decode(self.read_bytes(start, p.width))

    def set(self, p: pr.Param, value, rig: int | None = None) -> None:
        msg = pr.set_param(p, value, rig, self.device)
        start = pr.area_base(p.area, rig) + p.offset
        for i, b in enumerate(p.encode(value)):
            self.mem[start + i] = b
        self.write(msg)

    def select_rig(self, rig: int, done=None) -> None:
        """Play stored rig 0-9, then read it into the edit buffer."""
        self.write(pr.select_rig(rig, self.device))
        self.read_area("rig", None, done)

    def write_rig(self, rig: int, name: str, done=None) -> None:
        """Store the edit buffer as rig 0-9 under `name`."""
        p = pr.RIG["com.name"]
        self.set(p, name)
        self.write(pr.write_rig(rig, self.device))
        start = pr.rig_base(rig) + p.offset

        def got(_):
            self.rig_names[rig] = p.decode(self.read_bytes(start, p.width)).rstrip()
            if done:
                done()
        self._queue_read(start, p.width, got)
        self.tick()


class FakeUnit:
    """A pretend Tube Amp Expander that answers like the real one, for demo
    mode and the tests. It keeps its own memory filled with defaults."""

    NAMES = ["CLEAN PLEXI", "CRUNCH 4x12", "HIGH GAIN", "BLUES COMBO", "AMBIENT",
             "FOH TWEED", "LEAD BOOST", "BASS DI", "STUDIO V30", "QUIET NIGHT"]

    def __init__(self):
        self.mem: dict[int, int] = {}
        self.outbox: deque = deque()
        self.editor_mode = False
        self.current = 0

        def put(base, params):
            for p in params.values():
                for i, b in enumerate(p.encode(p.default)):
                    self.mem[base + p.offset + i] = b
        put(0, pr.SYSTEM)
        for r in range(pr.NUM_RIGS):
            put(pr.rig_base(r), pr.RIG)
            p = pr.RIG["com.name"]
            for i, b in enumerate(p.encode(self.NAMES[r])):
                self.mem[pr.rig_base(r) + p.offset + i] = b
            self._poke(pr.rig_base(r), pr.RIG["sim.preset_cab_type"], r * 2 % 22)
            self._poke(pr.rig_base(r), pr.RIG["delay.sw"], r % 2)
            self._poke(pr.rig_base(r), pr.RIG["rev.sw"], 1)
        self._copy_rig(0)
        irs = ["Greenback 4x12 SM57", "V30 2x12 Ribbon", "Bass 8x10 DI blend", "Tweed 1x12 Room"]
        for n in range(pr.NUM_IR_SLOTS):
            name = (irs[n] if n < len(irs) else "USER").ljust(pr.IR_NAME_LEN).encode()
            for i, b in enumerate(name):
                self.mem[pr.ir_slot_base(n) + i] = b
        self.mem[pr.to_linear(pr.CMD_COMM_LEVEL)] = pr.COMM_LEVEL
        for i, b in enumerate(b"3.00 040"):
            self.mem[pr.to_linear(pr.CMD_VERSION) + i] = b

    def _poke(self, base, p, v):
        for i, b in enumerate(p.encode(v)):
            self.mem[base + p.offset + i] = b

    def _copy_rig(self, r):
        src, dst = pr.rig_base(r), pr.rig_base(None)
        for a in [a for a in self.mem if src <= a < src + 0x4000]:
            self.mem[dst + a - src] = self.mem[a]

    def receive(self, msg: bytes) -> None:
        if msg == IDENTITY_REQUEST:
            self.outbox.append(bytes([0xF0, 0x7E, 0x10, 0x06, 0x02, 0x41, 0x59, 0x03,
                                      0x00, 0x00, 0x03, 0x00, 0x00, 0x00, 0xF7]))
            return
        rq = pr.parse_rq1(msg)
        if rq:
            start, n = rq
            for c in range(0, n, 128):     # the unit splits long replies
                m = min(128, n - c)
                data = bytes(self.mem.get(start + c + i, 0) for i in range(m))
                self.outbox.append(pr.dt1(pr.to_addr7(start + c), data))
            return
        got = pr.parse_dt1(msg)
        if not got:
            return
        addr, data = got
        if addr == pr.to_linear(pr.CMD_EDITOR_MODE):
            self.editor_mode = bool(data[0])
        elif addr == pr.to_linear(pr.CMD_RIG_SELECT):
            self.current = data[1]
            self._copy_rig(self.current)
        elif addr == pr.to_linear(pr.CMD_RIG_WRITE):
            r = data[1]
            src, dst = pr.rig_base(None), pr.rig_base(r)
            for a in [a for a in self.mem if src <= a < src + 0x4000]:
                self.mem[dst + a - src] = self.mem[a]
            self.outbox.append(msg)      # the unit echoes the write command
        else:
            for i, b in enumerate(data):
                self.mem[addr + i] = b
