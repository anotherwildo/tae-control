"""Rig Editor and Unit Setup pages: full editing over the editor protocol."""
from __future__ import annotations

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QPalette
from PySide6.QtWidgets import (QComboBox, QFormLayout, QGridLayout, QGroupBox,
                               QHBoxLayout, QHeaderView, QInputDialog, QLabel,
                               QLineEdit, QMessageBox, QPushButton,
                               QScrollArea, QSlider, QStackedWidget,
                               QTableWidget, QTabWidget, QVBoxLayout, QWidget)

from . import editor_spec as spec
from . import protocol as pr
from .device import Session

CHECK_CSS = ("QPushButton:checked { background: #3daee9; color: white; "
             "border: 1px solid #2a8fc7; font-weight: bold; }")


def hint(text: str) -> QLabel:
    l = QLabel(text)
    l.setWordWrap(True)
    l.setForegroundRole(QPalette.PlaceholderText)
    return l


class ParamWidget(QWidget):
    """One control for one parameter. Emits `edited(value)` on user change."""
    edited = Signal(object)

    def __init__(self, kind: str, p: pr.Param, extra):
        super().__init__()
        self.p, self.kind = p, kind
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        if kind == "switch":
            self.names = extra or ("Off", "On")
            self.w = QPushButton(self.names[0])
            self.w.setCheckable(True)
            self.w.setStyleSheet(CHECK_CSS)
            self.w.setMinimumWidth(90)
            self.w.toggled.connect(self._toggled)
            lay.addWidget(self.w)
            lay.addStretch()
        elif kind == "choice":
            self.w = QComboBox()
            self.set_options(extra)
            self.w.activated.connect(lambda _: self.edited.emit(self.w.currentData()))
            lay.addWidget(self.w, 1)
        else:
            self.fmt = extra or str
            self.w = QSlider(Qt.Horizontal)
            self.w.setRange(p.lo, p.hi)
            self.w.setPageStep(max(1, (p.hi - p.lo) // 20))
            self.val = QLabel()
            self.val.setMinimumWidth(70)
            self.val.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            self.w.valueChanged.connect(self._slid)
            lay.addWidget(self.w, 1)
            lay.addWidget(self.val)
        self.setEnabled(False)

    def set_options(self, options):
        cur = self.w.currentData()
        self.w.blockSignals(True)
        self.w.clear()
        for v, label in options:
            self.w.addItem(label, v)
        if cur is not None:
            self.w.setCurrentIndex(max(self.w.findData(cur), 0))
        self.w.blockSignals(False)

    def _toggled(self, on):
        self.w.setText(self.names[1 if on else 0])
        if not self.signalsBlocked():
            self.edited.emit(1 if on else 0)

    def _slid(self, v):
        self.val.setText(self.fmt(v))
        if not self.signalsBlocked():
            self.edited.emit(v)

    def show_value(self, v):
        self.blockSignals(True)
        self.w.blockSignals(self.kind == "choice")
        if v is None:
            self.setEnabled(False)
        elif self.kind == "switch":
            self.w.setChecked(bool(v))
            self.w.setText(self.names[1 if v else 0])
        elif self.kind == "choice":
            i = self.w.findData(v)
            if i < 0:
                self.w.addItem(f"({v})", v)
                i = self.w.count() - 1
            self.w.setCurrentIndex(i)
        else:
            self.w.setValue(int(v))
            self.val.setText(self.fmt(int(v)))
        self.w.blockSignals(False)
        self.blockSignals(False)


def build_pages(pages, params, on_edit) -> tuple[QTabWidget, dict[str, list[ParamWidget]]]:
    tabs = QTabWidget()
    widgets: dict[str, list[ParamWidget]] = {}
    for title, groups in pages:
        inner = QWidget()
        grid = QGridLayout(inner)
        for n, (gtitle, controls) in enumerate(groups):
            box = QGroupBox(gtitle)
            form = QFormLayout(box)
            for kind, pid, label, extra in controls:
                w = ParamWidget(kind, params[pid], extra)
                w.edited.connect(lambda v, pid=pid: on_edit(pid, v))
                widgets.setdefault(pid, []).append(w)
                form.addRow(label + ":", w)
            grid.addWidget(box, n // 2, n % 2, Qt.AlignTop)
        grid.setRowStretch(grid.rowCount(), 1)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(inner)
        tabs.addTab(scroll, title)
    return tabs, widgets


class EditorBase(QWidget):
    """Shared plumbing: connect prompt, pending-edit batching, refresh."""

    def __init__(self, session: Session, params, pages):
        super().__init__()
        self.session, self.params = session, params
        self.pending: dict[str, object] = {}
        self.flush_timer = QTimer(self, interval=60, singleShot=True, timeout=self.flush)
        self.stack = QStackedWidget()
        offline = QWidget()
        ol = QVBoxLayout(offline)
        ol.addStretch()
        self.offline_msg = QLabel()
        self.offline_msg.setWordWrap(True)
        self.offline_msg.setAlignment(Qt.AlignCenter)
        ol.addWidget(self.offline_msg)
        self.connect_btn = QPushButton("Connect to the unit")
        self.connect_btn.setMinimumHeight(40)
        ol.addWidget(self.connect_btn, 0, Qt.AlignCenter)
        ol.addStretch()
        self.stack.addWidget(offline)
        self.body = QWidget()
        self.stack.addWidget(self.body)
        self.tabs, self.widgets = build_pages(pages, params, self._edit)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(self.stack)
        self.set_online(False, "")

    def set_online(self, online: bool, why: str):
        self.stack.setCurrentIndex(1 if online else 0)
        self.offline_msg.setText(why or (
            "Ouroboros TAE Control reads and edits the unit's settings the same way BOSS's "
            "editor does. Plug the Tube Amp Expander in by USB and connect.\n\n"
            "Your rigs aren't changed until you press Write."))

    def rig(self):
        return None

    def _edit(self, pid, value):
        self.pending[pid] = value
        self.flush_timer.start()
        self.changed(pid)

    def changed(self, pid):
        pass

    def flush(self):
        for pid, v in self.pending.items():
            self.session.set(self.params[pid], v, self.rig())
        self.pending.clear()

    def refresh(self):
        for pid, ws in self.widgets.items():
            v = self.session.value(self.params[pid], self.rig())
            for w in ws:
                w.setEnabled(v is not None)
                w.show_value(v)


class RigEditor(EditorBase):
    def __init__(self, session: Session):
        super().__init__(session, pr.RIG, spec.RIG_PAGES)
        self.current = 0
        self.dirty = False
        lay = QVBoxLayout(self.body)
        top = QHBoxLayout()
        top.addWidget(QLabel("Rig:"))
        self.rig_combo = QComboBox()
        self.rig_combo.setMinimumWidth(220)
        self.rig_combo.activated.connect(self._pick)
        top.addWidget(self.rig_combo)
        top.addWidget(QLabel("Name:"))
        self.name = QLineEdit()
        self.name.setMaxLength(16)
        self.name.setPlaceholderText("16 characters")
        self.name.textEdited.connect(lambda _: self._mark(True))
        top.addWidget(self.name, 1)
        self.reload_btn = QPushButton("Undo changes")
        self.reload_btn.setToolTip("Read the stored rig back from the unit")
        self.reload_btn.clicked.connect(self.revert)
        self.write_btn = QPushButton("Write…")
        self.write_btn.setToolTip("Store these settings in a rig slot on the unit")
        self.write_btn.clicked.connect(self.write)
        top.addWidget(self.reload_btn)
        top.addWidget(self.write_btn)
        lay.addLayout(top)
        self.status = hint("")
        lay.addWidget(self.status)
        lay.addWidget(self.tabs, 1)
        self._mark(False)

    def fill_rigs(self):
        self.rig_combo.clear()
        for n, name in enumerate(self.session.rig_names):
            self.rig_combo.addItem(f"{n + 1}: {name or '…'}", n)
        self.rig_combo.setCurrentIndex(self.current)

    def fill_ir_names(self):
        opts = [(n, f"User {n + 1}: {name}" if name else f"User {n + 1}")
                for n, name in enumerate(self.session.ir_names)]
        for pid in ("sim.user_ir_a_type", "sim.user_ir_b_type"):
            for w in self.widgets.get(pid, []):
                w.set_options(opts)

    def load_current(self):
        """After connecting: show the rig the unit is playing."""
        num = self.session.value(pr.SYSTEM["setup.patch_number"])
        self.current = num if isinstance(num, int) and 0 <= num < pr.NUM_RIGS else 0
        self.fill_rigs()
        self.fill_ir_names()
        self.status.setText("Reading the rig…")
        self.session.read_area("rig", None, self._loaded)

    def _loaded(self):
        self.refresh()
        self.name.setText(self.session.rig_names[self.current])
        self._mark(False)

    def _pick(self, _):
        n = self.rig_combo.currentData()
        if n == self.current:
            return
        if self.dirty and QMessageBox.question(
                self, "Unsaved changes",
                f"Rig {self.current + 1} has changes that aren't written to the unit. "
                "Switch anyway and lose them?") != QMessageBox.Yes:
            self.rig_combo.setCurrentIndex(self.current)
            return
        self.flush()
        self.current = n
        self.status.setText(f"Switching to rig {n + 1}…")
        self.session.select_rig(n, self._loaded)

    def revert(self):
        self.flush()
        self.session.select_rig(self.current, self._loaded)

    def changed(self, pid):
        self._mark(True)

    def _mark(self, dirty: bool):
        self.dirty = dirty
        self.write_btn.setEnabled(True)
        self.reload_btn.setEnabled(dirty)
        n = self.current + 1
        self.status.setText(
            f"Editing rig {n} live. Changes aren't kept until you press Write." if dirty else
            f"Rig {n} as stored on the unit. Changes play straight away; press Write to keep them.")

    def write(self):
        names = [self.rig_combo.itemText(i) for i in range(self.rig_combo.count())]
        choice, ok = QInputDialog.getItem(
            self, "Write rig", "Store the current settings in:", names, self.current, False)
        if not ok:
            return
        slot = names.index(choice)
        if slot != self.current and QMessageBox.question(
                self, "Write rig", f"This replaces {choice}. Continue?") != QMessageBox.Yes:
            return
        self.flush()
        name = self.name.text() or "INIT RIG"
        self.status.setText("Writing…")

        def done():
            self.current = slot
            self.fill_rigs()
            self._mark(False)
            self.status.setText(f"Written to rig {slot + 1}.")
        self.session.write_rig(slot, name, done)


class UnitSetup(EditorBase):
    def __init__(self, session: Session, settings, on_cc_changed):
        super().__init__(session, pr.SYSTEM, spec.SYSTEM_PAGES)
        self.s, self.on_cc_changed = settings, on_cc_changed
        lay = QVBoxLayout(self.body)
        lay.addWidget(hint(
            "These are the unit's own settings. Changes are sent and stored on the unit "
            "straight away, as in BOSS's editor."))
        sync = QHBoxLayout()
        to_unit = QPushButton("Send TAE Control's CC numbers to the unit")
        to_unit.setToolTip("Sets the unit's receive CC numbers to the ones in TAE Control's Settings tab")
        to_unit.clicked.connect(self.cc_to_unit)
        from_unit = QPushButton("Use the unit's CC numbers in TAE Control")
        from_unit.clicked.connect(self.cc_from_unit)
        sync.addWidget(to_unit)
        sync.addWidget(from_unit)
        sync.addStretch()
        lay.addLayout(sync)
        self.version = hint("")
        lay.addWidget(self.tabs, 1)
        lay.addWidget(self.version)
        self._pc_page()

    def _pc_page(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.addWidget(hint("Which rig each incoming program change number calls up."))
        self.pc_table = QTableWidget(128, 1)
        self.pc_table.setHorizontalHeaderLabels(["Rig"])
        self.pc_table.setVerticalHeaderLabels([f"PC {n}" for n in range(1, 129)])
        self.pc_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.pc_boxes = []
        for n in range(128):
            cb = QComboBox()
            for v, label in spec.PC_MAP_OPTIONS:
                cb.addItem(label, v)
            cb.activated.connect(lambda _, n=n, cb=cb: self._edit(f"pcmap.pc{n + 1}", cb.currentData()))
            self.pc_table.setCellWidget(n, 0, cb)
            self.pc_boxes.append(cb)
        lay.addWidget(self.pc_table)
        self.tabs.addTab(w, "Program Changes")

    def refresh(self):
        super().refresh()
        for n, cb in enumerate(self.pc_boxes):
            v = self.session.value(pr.SYSTEM[f"pcmap.pc{n + 1}"])
            cb.setEnabled(v is not None)
            if v is not None:
                cb.setCurrentIndex(max(cb.findData(v), 0))
        ch = self.session.value(pr.SYSTEM["midi.rx_ch"])
        self.version.setText(f"Unit system program {self.session.version}" +
                             (f"  ·  receiving on channel {ch}" if ch else "  ·  MIDI receive is off"))

    def cc_to_unit(self):
        sets = {pid: self.s.cc.get(key, 0) for key, pid in spec.APP_CC_TO_UNIT.items()}
        sets = {pid: min(v, 95) for pid, v in sets.items()}
        lines = "\n".join(f"  {pid.split('.rx_cc_')[1].replace('_', ' ')}: "
                          f"{'CC ' + str(v) if v else 'off'}" for pid, v in sets.items())
        if QMessageBox.question(
                self, "Send CC numbers",
                f"Set the unit to receive on channel {self.s.channel} with:\n\n{lines}") != QMessageBox.Yes:
            return
        self._edit("midi.rx_ch", self.s.channel)
        for pid, v in sets.items():
            self._edit(pid, v)
        self.flush()
        self.refresh()

    def cc_from_unit(self):
        got = {key: self.session.value(pr.SYSTEM[pid]) for key, pid in spec.APP_CC_TO_UNIT.items()}
        if any(v is None for v in got.values()):
            return
        for key, v in got.items():
            self.s.cc[key] = v
        ch = self.session.value(pr.SYSTEM["midi.rx_ch"])
        if ch:
            self.s.channel = ch
        self.s.save()
        self.on_cc_changed()
        QMessageBox.information(self, "CC numbers", "Ouroboros TAE Control now uses the unit's CC numbers.")
