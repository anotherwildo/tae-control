"""TAE Control – Qt interface."""
from __future__ import annotations

import sys
import threading
import time
from pathlib import Path

import numpy as np
from PySide6.QtCore import QPointF, Qt, QTimer, QUrl
from PySide6.QtGui import (QAction, QColor, QDesktopServices, QFont,
                           QFontDatabase, QIcon, QPainter, QPalette,
                           QPen, QPolygonF)
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QCheckBox,
                               QComboBox, QDialog, QDialogButtonBox,
                               QFileDialog, QFormLayout, QGridLayout,
                               QGroupBox, QHBoxLayout, QHeaderView,
                               QInputDialog, QLabel, QLineEdit, QListWidget,
                               QListWidgetItem, QMainWindow, QMessageBox,
                               QPlainTextEdit, QPushButton, QSizePolicy,
                               QSpinBox, QSplitter, QTableWidget,
                               QTableWidgetItem, QTabWidget, QToolButton,
                               QVBoxLayout, QWidget)

from . import irlib, sysex
from .device import Session
from .editor_gui import RigEditor, UnitSetup
from .irs_gui import GetIRsTab
from .support import add_support_actions
from .tutor import add_tutor_action
from .model import (APP_ID, APP_NAME, BLOCKS, IR_SLOTS, Preset, Rig, Settings,
                    ir_dir)

HERE = Path(__file__).resolve().parent
ICON = HERE / "icons" / "tae-control.svg"
LINUX = sys.platform.startswith("linux")
OK_GREEN, WARN, BAD = "#27ae60", "#f67400", "#da4453"


def app_icon() -> QIcon:
    return QIcon(str(ICON)) if ICON.exists() else QIcon.fromTheme("audio-card")


# ------------------------------------------------------------------ theme
_SYSTEM: dict = {}


def apply_theme(app: QApplication, theme: str) -> None:
    if not _SYSTEM:
        _SYSTEM["style"] = app.style().name()
        _SYSTEM["palette"] = QPalette(app.palette())
    if theme == "system":
        app.setStyle(_SYSTEM["style"])
        app.setPalette(_SYSTEM["palette"])
        return
    app.setStyle("Fusion")
    if theme == "light":
        pal = app.style().standardPalette()
        pal.setColor(QPalette.Highlight, QColor("#3daee9"))
        app.setPalette(pal)
        return
    pal = QPalette()
    for role, c in {
        QPalette.Window: "#232629", QPalette.WindowText: "#eff0f1",
        QPalette.Base: "#1b1e20", QPalette.AlternateBase: "#26292c",
        QPalette.Text: "#eff0f1", QPalette.Button: "#31363b",
        QPalette.ButtonText: "#eff0f1", QPalette.BrightText: "#ffffff",
        QPalette.Highlight: "#3daee9", QPalette.HighlightedText: "#ffffff",
        QPalette.ToolTipBase: "#31363b", QPalette.ToolTipText: "#eff0f1",
        QPalette.PlaceholderText: "#7f8c8d", QPalette.Link: "#3daee9",
        QPalette.Mid: "#3b4045", QPalette.Dark: "#141618",
        QPalette.Shadow: "#0a0b0c", QPalette.Light: "#4d5359",
    }.items():
        pal.setColor(role, QColor(c))
    for role in (QPalette.WindowText, QPalette.Text, QPalette.ButtonText):
        pal.setColor(QPalette.Disabled, role, QColor("#6e7378"))
    pal.setColor(QPalette.Disabled, QPalette.Button, QColor("#2a2e32"))
    app.setPalette(pal)


TOGGLE_CSS = ("QPushButton:checked { background: #3daee9; color: white; "
              "border: 1px solid #2a8fc7; font-weight: bold; }")


# ------------------------------------------------------------- IR plot
class ResponsePlot(QWidget):
    def __init__(self):
        super().__init__()
        self.f = self.db = None
        self.title = ""
        self.setMinimumSize(320, 200)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    def show_ir(self, info):
        if info is None:
            self.f = self.db = None
            self.title = ""
        else:
            self.f, self.db = irlib.response(info)
            self.title = info.path.name
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        pal = self.palette()
        p.fillRect(self.rect(), pal.color(QPalette.Base))
        L, R, T, B = 44, 12, 22, 24
        w, h = self.width() - L - R, self.height() - T - B
        lo, hi = np.log10(20), np.log10(20000)
        X = lambda f: L + (np.log10(f) - lo) / (hi - lo) * w  # noqa: E731
        Y = lambda d: T + (-d) / 60 * h  # noqa: E731  (0..-60 dB)
        grid = QPen(pal.color(QPalette.Mid))
        text = pal.color(QPalette.PlaceholderText)
        small = QFont(self.font())
        small.setPointSizeF(small.pointSizeF() * 0.85)
        p.setFont(small)
        for f, lab in [(50, "50"), (100, "100"), (200, "200"), (500, "500"),
                       (1000, "1k"), (2000, "2k"), (5000, "5k"), (10000, "10k")]:
            x = X(f)
            p.setPen(grid)
            p.drawLine(QPointF(x, T), QPointF(x, T + h))
            p.setPen(text)
            p.drawText(QPointF(x - 10, T + h + 16), lab)
        for d in range(0, -61, -12):
            y = Y(d)
            p.setPen(grid)
            p.drawLine(QPointF(L, y), QPointF(L + w, y))
            p.setPen(text)
            p.drawText(QPointF(4, y + 4), f"{d} dB")
        if self.f is None:
            p.setPen(text)
            p.drawText(self.rect(), Qt.AlignCenter, "Select an IR to see its frequency response")
            return
        p.setPen(pal.color(QPalette.WindowText))
        p.drawText(QPointF(L, 15), self.title)
        poly = QPolygonF([QPointF(X(f), Y(max(d, -60))) for f, d in zip(self.f, self.db)])
        p.setPen(QPen(pal.color(QPalette.Highlight), 2))
        p.drawPolyline(poly)


class PrepareDialog(QDialog):
    def __init__(self, info, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Make a cleaned-up copy")
        f = QFormLayout(self)
        f.addRow(QLabel(f"<b>{info.path.name}</b><br>{info.rate} Hz · {info.fmt} · "
                        f"{'stereo' if info.channels == 2 else 'mono'} · {info.ms:.0f} ms"))
        self.length = QComboBox()
        self.length.addItem("500 ms (longest the unit uses)", 500)
        self.length.addItem("200 ms (tighter, less room)", 200)
        self.mono = QCheckBox("Fold stereo to mono")
        self.mono.setEnabled(info.channels > 1)
        self.norm = QCheckBox("Normalise peak to −0.5 dB")
        self.norm.setChecked(True)
        f.addRow("Length:", self.length)
        f.addRow(self.mono)
        f.addRow(self.norm)
        f.addRow(QLabel("Saved as a new 24-bit file next to the original."))
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        f.addRow(bb)


class PresetDialog(QDialog):
    def __init__(self, preset: Preset, settings: Settings, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Preset")
        self.preset = preset
        f = QFormLayout(self)
        self.name = QLineEdit(preset.name)
        self.rig = QComboBox()
        self.rig.addItem("Don't change rig", 0)
        for r in settings.rigs:
            self.rig.addItem(f"{r.name} (PC {r.pc})", r.pc)
        i = self.rig.findData(preset.rig_pc)
        self.rig.setCurrentIndex(max(i, 0))
        f.addRow("Name:", self.name)
        f.addRow("Rig:", self.rig)
        self.blocks = {}
        grid = QGridLayout()
        for n, (key, label) in enumerate(BLOCKS):
            c = QComboBox()
            c.addItem("Leave", None)
            c.addItem("On", True)
            c.addItem("Off", False)
            c.setCurrentIndex(c.findData(preset.blocks.get(key)) if key in preset.blocks else 0)
            if not settings.cc.get(key):
                c.setEnabled(False)
                c.setToolTip("Give this block a CC number in Settings first")
            self.blocks[key] = c
            grid.addWidget(QLabel(label), n // 2, (n % 2) * 2)
            grid.addWidget(c, n // 2, (n % 2) * 2 + 1)
        f.addRow("Blocks:", grid)
        self.bpm = QSpinBox()
        self.bpm.setRange(0, 300)
        self.bpm.setSpecialValueText("Don't tap")
        self.bpm.setSuffix(" BPM")
        self.bpm.setValue(preset.tap_bpm)
        self.bpm.setEnabled(bool(settings.tap_cc))
        f.addRow("Delay tempo:", self.bpm)
        self.notes = QLineEdit(preset.notes)
        self.notes.setPlaceholderText("e.g. song, venue, guitar")
        f.addRow("Notes:", self.notes)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        f.addRow(bb)

    def result_preset(self) -> Preset:
        blocks = {k: c.currentData() for k, c in self.blocks.items() if c.currentData() is not None}
        return Preset(self.name.text().strip() or "Untitled", self.rig.currentData(),
                      blocks, self.bpm.value(), self.notes.text(), self.preset.id)


# ------------------------------------------------------------ main window
class MainWindow(QMainWindow):
    def __init__(self, midi, settings: Settings, demo: bool = False):
        super().__init__()
        self.midi = midi
        self.demo = demo
        self.s = settings
        self.block_state: dict[str, bool] = {}
        self.current_pc = 0
        self.ir_infos: dict[str, object] = {}
        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(app_icon())
        self.resize(1000, 700)

        self._sx_buf = b""
        self.session = Session(self._send_sysex, lambda t: self._log(t))
        self.session.on_state = self._editor_state
        self.rig_editor = RigEditor(self.session)
        self.unit_setup = UnitSetup(self.session, self.s, self._cc_from_unit)
        for ed in (self.rig_editor, self.unit_setup):
            ed.connect_btn.clicked.connect(self.connect_editor)

        self.tabs = QTabWidget()
        self.tabs.addTab(self._control_tab(), QIcon.fromTheme("media-playback-start"), "Control")
        self.tabs.addTab(self.rig_editor, QIcon.fromTheme("document-edit"), "Rig Editor")
        self.tabs.addTab(self.unit_setup, QIcon.fromTheme("preferences-system"), "Unit Setup")
        self.tabs.addTab(self._ir_tab(), QIcon.fromTheme("audio-x-generic"), "IR Library")
        if demo:
            from .demo import FakeTone3000
            self.get_irs = GetIRsTab(self.s, self.reload_irs, FakeTone3000, demo=True)
        else:
            self.get_irs = GetIRsTab(self.s, self.reload_irs)
        self.tabs.addTab(self.get_irs, QIcon.fromTheme("download"), "Get IRs")
        self.monitor_tab = self._monitor_tab()
        self.tabs.addTab(self.monitor_tab, QIcon.fromTheme("utilities-terminal"), "MIDI Monitor")
        self.tabs.addTab(self._settings_tab(), QIcon.fromTheme("configure"), "Settings")
        self.setCentralWidget(self.tabs)

        self.dev_label = QLabel()
        self.statusBar().addPermanentWidget(self.dev_label)
        self._menu()

        self._connect_error = ""
        self.refresh_devices(auto=True)
        self.reload_irs()
        QTimer(self, interval=2000, timeout=lambda: self.refresh_devices(auto=True)).start()
        QTimer(self, interval=30, timeout=self._drain_midi).start()

    # ------------------------------------------------------ editor link
    def _send_sysex(self, msg: bytes):
        self.midi.sysex(msg)

    def connect_editor(self):
        if not self.midi.device:
            QMessageBox.information(self, APP_NAME, "The Tube Amp Expander isn't connected. "
                                    "Plug it in by USB and switch it on.")
            return
        self.session.connect()

    def _editor_state(self, state: str, why: str):
        online = state == "ready"
        for ed in (self.rig_editor, self.unit_setup):
            ed.set_online(online, why if state == "failed" else
                          "Connecting…" if state == "connecting" else "")
            ed.connect_btn.setEnabled(state != "connecting")
        if online:
            self.statusBar().showMessage(f"Editor connected · system program {self.session.version}", 5000)
            self.session.read_area("system", None, self._system_loaded)

    def _system_loaded(self):
        self.unit_setup.refresh()
        self.rig_editor.load_current()

    def _cc_from_unit(self):
        for key, sp in self.cc_spins.items():
            sp.blockSignals(True)
            sp.setValue(self.s.tap_cc if key == "tap" else self.s.cc.get(key, 0))
            sp.blockSignals(False)
        self.ch.blockSignals(True)
        self.ch.setValue(self.s.channel)
        self.ch.blockSignals(False)
        self._sync_blocks()

    # ----------------------------------------------------------- menus
    def _menu(self):
        m = self.menuBar().addMenu("&File")
        a = QAction(QIcon.fromTheme("document-open"), "Decode editor capture…", self)
        a.triggered.connect(self.decode_capture)
        m.addAction(a)
        a = QAction(QIcon.fromTheme("application-exit"), "&Quit", self)
        a.setShortcut("Ctrl+Q")
        a.triggered.connect(self.close)
        m.addAction(a)
        h = self.menuBar().addMenu("&Help")
        a = QAction("About", self)
        a.triggered.connect(lambda: QMessageBox.about(
            self, APP_NAME,
            f"<h3>{APP_NAME}</h3><p>Control and edit the BOSS WAZA Tube Amp Expander: "
            "switch rigs, edit every rig and unit setting, recall presets, and "
            "find and manage IRs.</p>"
            "<p>Unofficial. Not made by or affiliated with BOSS/Roland.</p>"))
        h.addAction(a)
        add_tutor_action(h, self, APP_NAME, "taecontrol", "tae-control")
        add_support_actions(h, self, APP_NAME)

    # --------------------------------------------------------- control
    def _control_tab(self) -> QWidget:
        w = QWidget()
        lay = QHBoxLayout(w)

        left = QVBoxLayout()
        rigs = QGroupBox("Rigs")
        rl = QVBoxLayout(rigs)
        self.rig_grid = QGridLayout()
        rl.addLayout(self.rig_grid)
        rb = QHBoxLayout()
        for text, fn in (("Add rig", self.add_rig), ("Rename…", self.rename_rig),
                         ("Remove", self.remove_rig)):
            b = QPushButton(text)
            b.clicked.connect(fn)
            rb.addWidget(b)
        rl.addLayout(rb)
        rl.addWidget(self._hint("Each rig sends a program change. Match the numbers to "
                                "the PC MAP set in the unit's MIDI settings."))
        left.addWidget(rigs)

        blocks = QGroupBox("Blocks")
        bl = QGridLayout(blocks)
        self.block_btns = {}
        for n, (key, label) in enumerate(BLOCKS):
            b = QPushButton(label)
            b.setCheckable(True)
            b.setMinimumHeight(40)
            b.setStyleSheet(TOGGLE_CSS)
            b.toggled.connect(lambda on, k=key: self.set_block(k, on))
            self.block_btns[key] = b
            bl.addWidget(b, n // 4, n % 4)
        tap = QHBoxLayout()
        self.bpm = QSpinBox()
        self.bpm.setRange(40, 300)
        self.bpm.setValue(120)
        self.bpm.setSuffix(" BPM")
        self.tap_btn = QPushButton("Tap tempo")
        self.tap_btn.clicked.connect(lambda: self.tap(self.bpm.value()))
        tap.addWidget(QLabel("Delay time:"))
        tap.addWidget(self.bpm)
        tap.addWidget(self.tap_btn)
        tap.addStretch()
        bl.addLayout(tap, 2, 0, 1, 4)
        left.addWidget(blocks)
        left.addStretch()

        right = QGroupBox("Presets")
        pl = QVBoxLayout(right)
        self.preset_list = QListWidget()
        self.preset_list.itemDoubleClicked.connect(lambda *_: self.recall_preset())
        pl.addWidget(self.preset_list)
        pb = QGridLayout()
        for i, (text, fn) in enumerate((("Recall", self.recall_preset),
                                        ("Save current…", self.save_current),
                                        ("Edit…", self.edit_preset),
                                        ("Delete", self.delete_preset))):
            b = QPushButton(text)
            b.clicked.connect(fn)
            pb.addWidget(b, i // 2, i % 2)
        pl.addLayout(pb)
        pl.addWidget(self._hint("A preset calls up a rig, then switches blocks on or off "
                                "and taps the delay tempo. Double-click to recall."))

        lw = QWidget()
        lw.setLayout(left)
        split = QSplitter()
        split.addWidget(lw)
        split.addWidget(right)
        split.setSizes([600, 380])
        lay.addWidget(split)
        self._fill_rigs()
        self._fill_presets()
        self._sync_blocks()
        return w

    @staticmethod
    def _hint(text: str) -> QLabel:
        l = QLabel(text)
        l.setWordWrap(True)
        l.setForegroundRole(QPalette.PlaceholderText)
        return l

    def _fill_rigs(self):
        while self.rig_grid.count():
            self.rig_grid.takeAt(0).widget().deleteLater()
        self.rig_btns = []
        for n, r in enumerate(self.s.rigs):
            b = QPushButton(f"{r.name}\nPC {r.pc}")
            b.setCheckable(True)
            b.setChecked(r.pc == self.current_pc)
            b.setMinimumHeight(56)
            b.setStyleSheet(TOGGLE_CSS)
            b.clicked.connect(lambda _=False, rig=r: self.select_rig(rig))
            self.rig_btns.append((r, b))
            self.rig_grid.addWidget(b, n // 4, n % 4)

    def _sync_blocks(self):
        for key, b in self.block_btns.items():
            cc = self.s.cc.get(key, 0)
            b.blockSignals(True)
            b.setEnabled(bool(cc))
            b.setChecked(self.block_state.get(key, False))
            b.setToolTip(f"CC {cc}" if cc else "Assign a CC number in Settings")
            b.blockSignals(False)
        self.tap_btn.setEnabled(bool(self.s.tap_cc))
        self.tap_btn.setToolTip(f"CC {self.s.tap_cc}" if self.s.tap_cc
                                else "Assign a tap-tempo CC in Settings")

    def _send(self, fn, *args) -> bool:
        try:
            fn(*args)
            return True
        except Exception as e:  # noqa: BLE001
            self.statusBar().showMessage(f"Couldn't send: {e}", 5000)
            return False

    def select_rig(self, rig: Rig):
        if self._send(self.midi.program_change, self.s.channel, rig.pc):
            self.current_pc = rig.pc
            self.statusBar().showMessage(f"{rig.name} (PC {rig.pc})", 3000)
        for r, b in self.rig_btns:
            b.setChecked(r.pc == self.current_pc)

    def set_block(self, key: str, on: bool):
        cc = self.s.cc.get(key, 0)
        if cc and self._send(self.midi.control_change, self.s.channel, cc, 127 if on else 0):
            self.block_state[key] = on
        else:
            self._sync_blocks()

    def tap(self, bpm: int):
        if not self.s.tap_cc:
            return
        cc, ch = self.s.tap_cc, self.s.channel
        threading.Thread(target=lambda: self._send(self.midi.tap, ch, cc, bpm),
                         daemon=True).start()
        self.statusBar().showMessage(f"Tapping {bpm} BPM…", 3000)

    def add_rig(self):
        used = {r.pc for r in self.s.rigs}
        pc = next(i for i in range(1, 129) if i not in used) if len(used) < 128 else 128
        name, ok = QInputDialog.getText(self, "Add rig", f"Name for PC {pc}:", text=f"Rig {pc}")
        if ok:
            self.s.rigs.append(Rig(name.strip() or f"Rig {pc}", pc))
            self._changed()

    def _pick_rig(self, title: str) -> Rig | None:
        names = [f"{r.name} (PC {r.pc})" for r in self.s.rigs]
        if not names:
            return None
        name, ok = QInputDialog.getItem(self, title, "Rig:", names, 0, False)
        return self.s.rigs[names.index(name)] if ok else None

    def rename_rig(self):
        r = self._pick_rig("Rename rig")
        if r:
            name, ok = QInputDialog.getText(self, "Rename rig", "Name:", text=r.name)
            if ok:
                pc, ok2 = QInputDialog.getInt(self, "Rename rig", "Program change:", r.pc, 1, 128)
                r.name, r.pc = name.strip() or r.name, pc if ok2 else r.pc
                self._changed()

    def remove_rig(self):
        r = self._pick_rig("Remove rig")
        if r:
            self.s.rigs.remove(r)
            self._changed()

    # presets
    def _fill_presets(self):
        self.preset_list.clear()
        for p in self.s.presets:
            rig = next((r.name for r in self.s.rigs if r.pc == p.rig_pc), None)
            bits = [rig] if rig else []
            on = [lab for k, lab in BLOCKS if p.blocks.get(k) is True]
            if on:
                bits.append("+" + ", +".join(on))
            if p.tap_bpm:
                bits.append(f"{p.tap_bpm} BPM")
            it = QListWidgetItem(p.name + (f"\n   {' · '.join(bits)}" if bits else ""))
            it.setData(Qt.UserRole, p.id)
            if p.notes:
                it.setToolTip(p.notes)
            self.preset_list.addItem(it)

    def _sel_preset(self) -> Preset | None:
        it = self.preset_list.currentItem()
        pid = it.data(Qt.UserRole) if it else None
        return next((p for p in self.s.presets if p.id == pid), None)

    def recall_preset(self):
        p = self._sel_preset()
        if not p:
            return
        if p.rig_pc:
            rig = next((r for r in self.s.rigs if r.pc == p.rig_pc), Rig("", p.rig_pc))
            self.select_rig(rig)
            QApplication.processEvents()
            time.sleep(0.05)  # let the unit load the rig before changing blocks
        for key, on in p.blocks.items():
            if self.s.cc.get(key):
                self.set_block(key, on)
        self._sync_blocks()
        if p.tap_bpm:
            self.tap(p.tap_bpm)
        self.statusBar().showMessage(f"Recalled “{p.name}”", 3000)

    def save_current(self):
        p = Preset("New preset", self.current_pc,
                   {k: v for k, v in self.block_state.items() if self.s.cc.get(k)})
        dlg = PresetDialog(p, self.s, self)
        if dlg.exec() == QDialog.Accepted:
            self.s.presets.append(dlg.result_preset())
            self._changed()

    def edit_preset(self):
        p = self._sel_preset()
        if p:
            dlg = PresetDialog(p, self.s, self)
            if dlg.exec() == QDialog.Accepted:
                self.s.presets[self.s.presets.index(p)] = dlg.result_preset()
                self._changed()

    def delete_preset(self):
        p = self._sel_preset()
        if p and QMessageBox.question(self, "Delete preset", f"Delete “{p.name}”?") == QMessageBox.Yes:
            self.s.presets.remove(p)
            self._changed()

    def _changed(self):
        self.s.save()
        self._fill_rigs()
        self._fill_presets()
        self._sync_blocks()

    # ------------------------------------------------------------- IRs
    def _ir_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        top = QSplitter()

        lib = QWidget()
        ll = QVBoxLayout(lib)
        ll.setContentsMargins(0, 0, 0, 0)
        self.ir_table = QTableWidget(0, 5)
        self.ir_table.setHorizontalHeaderLabels(["IR", "Rate", "Format", "Length", "Check"])
        self.ir_table.verticalHeader().hide()
        self.ir_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.ir_table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.ir_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        hh = self.ir_table.horizontalHeader()
        hh.setSectionResizeMode(QHeaderView.ResizeToContents)
        hh.setSectionResizeMode(0, QHeaderView.Stretch)
        self.ir_table.itemSelectionChanged.connect(self._ir_selected)
        ll.addWidget(self.ir_table)
        bl = QHBoxLayout()
        for text, icon, fn in (("Import…", "document-import", self.import_irs),
                               ("Clean-up copy…", "edit-cut", self.prepare_ir),
                               ("Remove", "edit-delete", self.remove_ir),
                               ("Open folder", "folder-open", self.open_ir_folder)):
            b = QPushButton(QIcon.fromTheme(icon), text)
            b.clicked.connect(fn)
            bl.addWidget(b)
        ll.addLayout(bl)
        top.addWidget(lib)
        pw = QWidget()
        pv = QVBoxLayout(pw)
        pv.setContentsMargins(0, 0, 0, 0)
        self.plot = ResponsePlot()
        self.ir_note = QLabel()
        self.ir_note.setWordWrap(True)
        pv.addWidget(self.plot, 1)
        pv.addWidget(self.ir_note)
        top.addWidget(pw)
        top.setSizes([560, 420])
        lay.addWidget(top, 3)

        slots = QGroupBox(f"Slot plan  (USER 1–{IR_SLOTS})")
        sl = QVBoxLayout(slots)
        self.slot_table = QTableWidget(IR_SLOTS, 2)
        self.slot_table.setHorizontalHeaderLabels(["Slot", "IR"])
        self.slot_table.verticalHeader().hide()
        self.slot_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.slot_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        sl.addWidget(self.slot_table)
        row = QHBoxLayout()
        exp = QPushButton(QIcon.fromTheme("document-export"), "Export numbered folder…")
        exp.clicked.connect(self.export_slots)
        row.addWidget(exp)
        row.addWidget(self._hint(
            "Plan which IR goes in which USER slot. Sending IRs straight to the unit "
            "comes once the editor's protocol is decoded; until then, export the "
            "numbered folder and load it with BOSS's editor on Windows."), 1)
        sl.addLayout(row)
        lay.addWidget(slots, 2)
        return w

    def reload_irs(self):
        self.ir_infos.clear()
        rows = []
        for p in sorted(ir_dir().glob("*.wav"), key=lambda p: p.name.lower()):
            try:
                info = irlib.read_wav(p)
                self.ir_infos[p.name] = info
                rows.append((p.name, info, info.problems()))
            except irlib.WavError as e:
                rows.append((p.name, None, [str(e)]))
        self.ir_table.setRowCount(len(rows))
        for i, (name, info, probs) in enumerate(rows):
            cells = [name, f"{info.rate / 1000:g} kHz" if info else "—",
                     (f"{info.fmt}, {'stereo' if info.channels == 2 else 'mono'}") if info else "—",
                     f"{info.ms:.0f} ms" if info else "—",
                     "OK" if not probs else f"⚠ {len(probs)} issue{'s' if len(probs) > 1 else ''}"]
            for c, text in enumerate(cells):
                it = QTableWidgetItem(text)
                if c == 0:
                    it.setData(Qt.UserRole, name)
                if c == 4:
                    it.setForeground(QColor(OK_GREEN if not probs else WARN))
                    it.setToolTip("\n".join(probs) or "Ready for the unit")
                self.ir_table.setItem(i, c, it)
        names = [r[0] for r in rows]
        for slot in range(1, IR_SLOTS + 1):
            self.slot_table.setItem(slot - 1, 0, QTableWidgetItem(f"USER {slot}"))
            combo = QComboBox()
            combo.addItem("— empty —", "")
            for n in names:
                combo.addItem(n, n)
            cur = self.s.slots.get(str(slot), "")
            idx = combo.findData(cur)
            if cur and idx < 0:
                combo.addItem(f"{cur} (missing)", cur)
                idx = combo.count() - 1
            combo.setCurrentIndex(max(idx, 0))
            combo.currentIndexChanged.connect(
                lambda _i, s=slot, c=combo: self._set_slot(s, c.currentData()))
            self.slot_table.setCellWidget(slot - 1, 1, combo)
        self.plot.show_ir(None)

    def _set_slot(self, slot: int, name: str):
        if name:
            self.s.slots[str(slot)] = name
        else:
            self.s.slots.pop(str(slot), None)
        self.s.save()

    def _sel_ir(self):
        r = self.ir_table.currentRow()
        it = self.ir_table.item(r, 0) if r >= 0 else None
        return it.data(Qt.UserRole) if it else None

    def _ir_selected(self):
        name = self._sel_ir()
        info = self.ir_infos.get(name)
        self.plot.show_ir(info)
        if not name:
            self.ir_note.clear()
        elif info is None:
            self.ir_note.setText(f"<span style='color:{BAD}'>Can't read this file.</span>")
        elif probs := info.problems():
            fix = (" “Clean-up copy” can fix the length." if any("ms long" in p for p in probs)
                   else "")
            self.ir_note.setText(f"<span style='color:{WARN}'>⚠ " + "<br>⚠ ".join(probs)
                                 + f"</span>{fix}")
        else:
            self.ir_note.setText(f"<span style='color:{OK_GREEN}'>✓ Ready for the unit.</span>")

    def import_irs(self):
        files, _ = QFileDialog.getOpenFileNames(self, "Import IRs", str(Path.home()),
                                                "WAV files (*.wav *.WAV)")
        bad = []
        for f in files:
            try:
                irlib.import_file(f, ir_dir())
            except (irlib.WavError, OSError) as e:
                bad.append(f"{Path(f).name}: {e}")
        self.reload_irs()
        if bad:
            QMessageBox.warning(self, "Some files weren't imported", "\n".join(bad))
        elif files:
            self.statusBar().showMessage(f"Imported {len(files)} IR(s)", 4000)

    def prepare_ir(self):
        info = self.ir_infos.get(self._sel_ir())
        if not info:
            return
        dlg = PrepareDialog(info, self)
        if dlg.exec() != QDialog.Accepted:
            return
        ms = dlg.length.currentData()
        s = irlib.prepare(info, ms, dlg.mono.isChecked(), dlg.norm.isChecked())
        out = info.path.with_name(f"{info.path.stem} ({ms}ms).wav")
        irlib.write_wav24(out, s, info.rate)
        self.reload_irs()
        self.statusBar().showMessage(f"Saved {out.name}", 4000)

    def remove_ir(self):
        name = self._sel_ir()
        if name and QMessageBox.question(self, "Remove IR",
                                         f"Delete {name} from the library?") == QMessageBox.Yes:
            (ir_dir() / name).unlink(missing_ok=True)
            self.reload_irs()

    def open_ir_folder(self):
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(ir_dir())))

    def export_slots(self):
        if not self.s.slots:
            QMessageBox.information(self, APP_NAME, "Assign at least one IR to a slot first.")
            return
        dest = QFileDialog.getExistingDirectory(self, "Export to folder", str(Path.home()))
        if not dest:
            return
        n = 0
        for slot, name in sorted(self.s.slots.items(), key=lambda kv: int(kv[0])):
            src = ir_dir() / name
            if src.exists():
                (Path(dest) / f"USER {int(slot):02d} - {name}").write_bytes(src.read_bytes())
                n += 1
        self.statusBar().showMessage(f"Exported {n} IR(s) to {dest}", 5000)

    # --------------------------------------------------------- monitor
    def _monitor_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.addWidget(self._hint(
            "Everything the unit sends shows up here. Change a setting on the unit's "
            "front panel to see whether it reports it. Use File → Decode editor capture… "
            "to read a USB capture made on Windows (see CAPTURE.md)."))
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setFont(QFontDatabase.systemFont(QFontDatabase.FixedFont))
        self.log.setMaximumBlockCount(5000)
        lay.addWidget(self.log)
        self.sysex_log: list[bytes] = []
        row = QHBoxLayout()
        ident = QPushButton("Ask unit to identify itself")
        ident.clicked.connect(self.identity)
        self.hex_in = QLineEdit()
        self.hex_in.setPlaceholderText("F0 … F7  (send your own SysEx)")
        send = QPushButton("Send")
        send.clicked.connect(self.send_hex)
        self.hex_in.returnPressed.connect(self.send_hex)
        save = QPushButton(QIcon.fromTheme("document-save"), "Save SysEx…")
        save.clicked.connect(self.save_syx)
        clear = QPushButton(QIcon.fromTheme("edit-clear"), "Clear")
        clear.clicked.connect(lambda: (self.log.clear(), self.sysex_log.clear()))
        for x in (ident, self.hex_in, send, save, clear):
            row.addWidget(x, 1 if x is self.hex_in else 0)
        lay.addLayout(row)
        return w

    def _log(self, text: str):
        self.log.appendPlainText(time.strftime("%H:%M:%S  ") + text)

    def _drain_midi(self):
        q = getattr(self.midi, "incoming", None)
        while q is not None and not q.empty():
            _, ev = q.get_nowait()
            name = type(ev).__name__.replace("Event", "")
            if name == "SysEx":
                chunk = bytes(ev.data)
                # ALSA may deliver a long message in pieces: join them up.
                self._sx_buf = chunk if chunk[:1] == b"\xF0" else self._sx_buf + chunk
                if not self._sx_buf.endswith(b"\xF7"):
                    continue
                data, self._sx_buf = self._sx_buf, b""
                self.sysex_log.append(data)
                self.session.feed(data)
                if not self.session.busy:
                    self._log("← " + sysex.describe(data))
            elif name == "ProgramChange":
                self._log(f"← Program change {ev.value + 1} on ch {ev.channel + 1}")
            elif name == "ControlChange":
                self._log(f"← CC {ev.param} = {ev.value} on ch {ev.channel + 1}")
            elif name in ("Clock", "ActiveSensing"):
                continue
            else:
                self._log(f"← {name}")
        self.session.tick()

    def identity(self):
        if self._send(self.midi.sysex, sysex.IDENTITY_REQUEST):
            self._log("→ Identity request")

    def send_hex(self):
        try:
            data = bytes.fromhex(self.hex_in.text().replace(",", " "))
        except ValueError:
            self.statusBar().showMessage("That isn't valid hex", 4000)
            return
        if len(data) < 3 or data[0] != 0xF0 or data[-1] != 0xF7:
            self.statusBar().showMessage("SysEx must start with F0 and end with F7", 4000)
            return
        if self._send(self.midi.sysex, data):
            self._log("→ " + sysex.describe(data))

    def save_syx(self):
        if not self.sysex_log:
            QMessageBox.information(self, APP_NAME, "No SysEx received yet.")
            return
        path, _ = QFileDialog.getSaveFileName(self, "Save SysEx", str(Path.home() / "tae.syx"),
                                              "SysEx (*.syx)")
        if path:
            Path(path).write_bytes(b"".join(self.sysex_log))

    def decode_capture(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Open capture", str(Path.home()),
            "USB captures and SysEx (*.pcapng *.pcap *.syx);;All files (*)")
        if not path:
            return
        from . import capture
        try:
            if path.lower().endswith(".syx"):
                msgs = sysex.split_sysex(Path(path).read_bytes())
                text = "\n".join(sysex.describe(m) for m in msgs) or "No SysEx found."
            else:
                text, _, _ = capture.report(path)
                Path(path).with_name(Path(path).stem + "-report.txt").write_text(
                    text, encoding="utf-8")
        except Exception as e:  # noqa: BLE001
            QMessageBox.warning(self, APP_NAME, f"Couldn't read that file:\n{e}")
            return
        self.tabs.setCurrentWidget(self.monitor_tab)
        self.log.appendPlainText(text)

    # -------------------------------------------------------- settings
    def _settings_tab(self) -> QWidget:
        w = QWidget()
        outer = QVBoxLayout(w)
        dev = QGroupBox("Connection")
        f = QFormLayout(dev)
        row = QHBoxLayout()
        self.dev_combo = QComboBox()
        self.dev_combo.activated.connect(self._pick_device)
        ref = QToolButton()
        ref.setIcon(QIcon.fromTheme("view-refresh"))
        if ref.icon().isNull():
            ref.setText("↻")
        ref.setToolTip("Look for MIDI ports again")
        ref.clicked.connect(lambda: self.refresh_devices(auto=False))
        row.addWidget(self.dev_combo, 1)
        row.addWidget(ref)
        f.addRow("MIDI port:", row)
        self.ch = QSpinBox()
        self.ch.setRange(1, 16)
        self.ch.setValue(self.s.channel)
        self.ch.valueChanged.connect(lambda v: self._set("channel", v))
        f.addRow("Unit's receive channel:", self.ch)
        outer.addWidget(dev)

        ccs = QGroupBox("Control change numbers")
        g = QGridLayout(ccs)
        g.addWidget(self._hint(
            "These must match SYSTEM → MIDI SETTING on the unit. They're off from the "
            "factory, so enter the numbers you want here, then send them to the unit from "
            "Unit Setup. 0 = not used."), 0, 0, 1, 4)
        self.cc_spins = {}
        items = BLOCKS + [("tap", "Tap tempo")]
        for n, (key, label) in enumerate(items):
            sp = QSpinBox()
            sp.setRange(0, 127)
            sp.setSpecialValueText("Off")
            sp.setValue(self.s.tap_cc if key == "tap" else self.s.cc.get(key, 0))
            sp.valueChanged.connect(lambda v, k=key: self._set_cc(k, v))
            self.cc_spins[key] = sp
            g.addWidget(QLabel(label + ":"), 1 + n // 2, (n % 2) * 2)
            g.addWidget(sp, 1 + n // 2, (n % 2) * 2 + 1)
        outer.addWidget(ccs)

        look = QGroupBox("Appearance")
        lf = QFormLayout(look)
        self.theme = QComboBox()
        for k, t in (("dark", "Dark"), ("light", "Light"), ("system", "Follow system (KDE)" if LINUX else "Follow system")):
            self.theme.addItem(t, k)
        self.theme.setCurrentIndex(max(self.theme.findData(self.s.theme), 0))
        self.theme.currentIndexChanged.connect(self._set_theme)
        lf.addRow("Theme:", self.theme)
        outer.addWidget(look)
        outer.addStretch()
        return w

    def _set(self, attr, value):
        setattr(self.s, attr, value)
        self.s.save()

    def _set_cc(self, key, v):
        if key == "tap":
            self.s.tap_cc = v
        else:
            self.s.cc[key] = v
        self.s.save()
        self._sync_blocks()

    def _set_theme(self):
        self.s.theme = self.theme.currentData()
        self.s.save()
        apply_theme(QApplication.instance(), self.s.theme)
        self.plot.update()

    # ---------------------------------------------------------- devices
    def refresh_devices(self, auto: bool):
        try:
            ports = self.midi.list_ports()
        except Exception:  # noqa: BLE001
            ports = []
        keys = [p.key for p in ports]
        if [self.dev_combo.itemData(i) for i in range(self.dev_combo.count())] != keys:
            self.dev_combo.clear()
            for p in ports:
                self.dev_combo.addItem(("★ " if p.looks_like_tae else "") + p.name, p.key)
        self._ports = {p.key: p for p in ports}
        dev = self.midi.device
        if dev and dev.key not in self._ports:
            self.midi.forget()
            dev = None
            if self.session.state != "offline":
                self.session.disconnect()
        if dev is None and auto:
            want = self._ports.get(self.s.device) or next(
                (p for p in ports if p.looks_like_tae), None)
            if want:
                self._connect(want)
                dev = self.midi.device
        if dev:
            self.dev_combo.setCurrentIndex(max(self.dev_combo.findData(dev.key), 0))
            self.dev_label.setText(f"● Connected: {dev.name}")
            self.dev_label.setStyleSheet(f"color: {OK_GREEN}")
        else:
            busy = self._connect_error and any(p.looks_like_tae for p in ports)
            self.dev_label.setText("○ Tube Amp Expander found, but it can't be opened" if busy else
                                   "○ Tube Amp Expander not found – plug it in by USB")
            self.dev_label.setToolTip(self._connect_error if busy else "")
            self.dev_label.setStyleSheet(f"color: {WARN}")

    def _connect(self, port):
        try:
            self.midi.connect(port)
            self.s.device = port.key
            self.s.save()
            self._connect_error = ""
            self._log(f"Connected to {port.client} – {port.name}")
        except Exception as e:  # noqa: BLE001
            self._connect_error = str(e)
            self.statusBar().showMessage(f"Couldn't connect: {e}", 5000)

    def _pick_device(self):
        p = self._ports.get(self.dev_combo.currentData())
        if p:
            self._connect(p)
            self.refresh_devices(auto=False)

    def closeEvent(self, e):
        self.s.save()
        if self.session.state == "ready":
            self.rig_editor.flush()
            self.unit_setup.flush()
            try:
                self.session.disconnect()
            except Exception:  # noqa: BLE001
                pass
        self.midi.close()
        e.accept()


def main(argv=None) -> int:
    argv = list(sys.argv if argv is None else argv)
    app = QApplication(argv)
    app.setApplicationName(APP_NAME)
    app.setDesktopFileName(APP_ID)
    app.setWindowIcon(app_icon())
    settings = Settings.load()
    apply_theme(app, settings.theme)
    if "--demo" in argv:
        from .demo import DemoMidi
        midi = DemoMidi()
    else:
        try:
            if LINUX:
                from .midi import Midi
            else:
                from .midi_portable import Midi
            midi = Midi()
        except Exception as e:  # noqa: BLE001
            QMessageBox.critical(None, APP_NAME, f"Could not open {'ALSA ' if LINUX else ''}MIDI.\n\n{e}")
            return 1
    win = MainWindow(midi, settings, demo="--demo" in argv)
    win.show()
    return app.exec()

