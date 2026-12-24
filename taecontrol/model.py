"""Settings, rigs, presets and the IR slot plan, saved as JSON."""
from __future__ import annotations

import json
import os
import sys
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path

APP_NAME = "Ouroboros TAE Control"
# what other programs see as its MIDI name; saved connections depend on it
MIDI_NAME = "TAE Control"
APP_ID = "tae-control"

# Blocks that the Tube Amp Expander can switch on/off by MIDI CC. The CC
# numbers are whatever you assign in the unit's SYSTEM > MIDI SETTING page
# (they are OFF from the factory). The Unit Setup tab can copy them either way.
BLOCKS = [
    ("fx_loop", "FX Loop"),
    ("compressor", "Compressor"),
    ("delay", "Delay"),
    ("reverb", "Reverb"),
    ("eq", "Line out EQ"),
    ("solo", "Speaker out solo/EQ"),
    ("amp_ctl1", "Amp Ctl"),
    ("amp_ctl2", "Amp Ctl 2"),
]
IR_SLOTS = 32  # original WAZA Tube Amp Expander, system program 2.0+


DEVICE_HINTS = ("waza", "tube amp", "tae")


@dataclass(frozen=True)
class Port:
    """A MIDI port, with the MIDI link's own address for it."""
    client_id: int | str
    port_id: int | str
    client: str
    name: str

    @property
    def key(self) -> str:
        return f"{self.client}::{self.name}"

    @property
    def addr(self):
        return (self.client_id, self.port_id)

    @property
    def looks_like_tae(self) -> bool:
        text = f"{self.client} {self.name}".lower()
        return any(h in text for h in DEVICE_HINTS)


def _base(var: str, linux: str) -> Path:
    if os.environ.get(var):
        return Path(os.environ[var])
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support"
    if sys.platform == "win32":
        return Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
    return Path.home() / linux


def config_dir() -> Path:
    p = _base("XDG_CONFIG_HOME", ".config") / APP_ID
    p.mkdir(parents=True, exist_ok=True)
    return p


def data_dir() -> Path:
    p = _base("XDG_DATA_HOME", ".local/share") / APP_ID
    p.mkdir(parents=True, exist_ok=True)
    return p


def ir_dir() -> Path:
    p = data_dir() / "irs"
    p.mkdir(parents=True, exist_ok=True)
    return p


@dataclass
class Rig:
    name: str
    pc: int  # 1-128, as shown in the editor's RIG MIDI / PC MAP


@dataclass
class Preset:
    """A named setup: a rig to call up, then block states to apply on top.
    A block set to None is left as the rig has it."""
    name: str
    rig_pc: int = 0                       # 0 = don't change rig
    blocks: dict = field(default_factory=dict)  # block key -> True/False/None
    tap_bpm: int = 0                      # 0 = don't tap
    notes: str = ""
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])


@dataclass
class Settings:
    device: str = ""          # "client::port" of the unit's MIDI port
    channel: int = 1          # the unit's MIDI RX CH (1-16)
    cc: dict = field(default_factory=lambda: {k: 0 for k, _ in BLOCKS})
    tap_cc: int = 0
    rigs: list = field(default_factory=lambda: [Rig(f"Rig {i}", i) for i in range(1, 5)])
    presets: list = field(default_factory=list)
    slots: dict = field(default_factory=dict)  # "1".."32" -> IR file name
    theme: str = "dark"
    t3k_client_id: str = ""   # TONE3000 publishable key (see tone3000.com/api)

    @property
    def path(self) -> Path:
        return config_dir() / "settings.json"

    def save(self) -> None:
        d = asdict(self)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(d, indent=2), encoding="utf-8")
        tmp.replace(self.path)

    @classmethod
    def load(cls) -> "Settings":
        s = cls()
        try:
            d = json.loads(s.path.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError):
            return s
        s.device = d.get("device", "")
        s.channel = int(d.get("channel", 1))
        s.cc.update({k: int(v) for k, v in d.get("cc", {}).items() if k in s.cc})
        s.tap_cc = int(d.get("tap_cc", 0))
        if "rigs" in d:
            s.rigs = [Rig(**r) for r in d["rigs"]]
        s.presets = [Preset(**p) for p in d.get("presets", [])]
        s.slots = {str(k): v for k, v in d.get("slots", {}).items()}
        s.theme = d.get("theme", "dark")
        s.t3k_client_id = d.get("t3k_client_id", "")
        return s
