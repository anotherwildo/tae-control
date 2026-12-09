"""Get IRs tab: free packs and the TONE3000 library."""
from __future__ import annotations

import queue
import threading
import webbrowser
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QDialog,
                               QFileDialog, QGroupBox, QHBoxLayout,
                               QHeaderView, QLabel, QLineEdit, QMessageBox,
                               QPushButton, QSplitter, QTableWidget,
                               QTableWidgetItem, QVBoxLayout, QWidget)

from . import irsources as src
from .editor_gui import hint
from .model import ir_dir

INSTRUMENTS = [("all", "Guitar and bass"), ("guitar", "Guitar"), ("bass", "Bass")]


class Worker:
    """Run blocking calls off the GUI thread; results come back on a timer."""

    def __init__(self, parent):
        self.q: queue.Queue = queue.Queue()
        QTimer(parent, interval=100, timeout=self._drain).start()

    def run(self, fn, done, fail):
        def go():
            try:
                self.q.put((done, fn()))
            except Exception as e:  # noqa: BLE001
                self.q.put((fail, e))
        threading.Thread(target=go, daemon=True).start()

    def call_soon(self, fn, *args):
        self.q.put((lambda a: fn(*a), args))

    def _drain(self):
        while not self.q.empty():
            cb, val = self.q.get_nowait()
            cb(val)


def table(headers):
    t = QTableWidget(0, len(headers))
    t.setHorizontalHeaderLabels(headers)
    t.setSelectionBehavior(QAbstractItemView.SelectRows)
    t.setSelectionMode(QAbstractItemView.SingleSelection)
    t.setEditTriggers(QAbstractItemView.NoEditTriggers)
    t.verticalHeader().hide()
    t.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
    t.horizontalHeader().setStretchLastSection(True)
    return t


class SignInDialog(QDialog):
    def __init__(self, info: dict, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Sign in to TONE3000")
        lay = QVBoxLayout(self)
        url = info.get("verification_uri_complete") or info.get("verification_uri") or src.T3K_SITE
        lay.addWidget(QLabel("Your browser should open TONE3000. Sign in there and enter this code:"))
        code = QLabel(info.get("user_code", "?"))
        f = code.font()
        f.setPointSize(f.pointSize() * 2)
        f.setBold(True)
        code.setFont(f)
        code.setAlignment(Qt.AlignCenter)
        code.setTextInteractionFlags(Qt.TextSelectableByMouse)
        lay.addWidget(code)
        link = QLabel(f'<a href="{url}">{url}</a>')
        link.setOpenExternalLinks(True)
        lay.addWidget(link)
        self.status = hint("Waiting for you to approve TAE Control…")
        lay.addWidget(self.status)
        cancel = QPushButton("Cancel")
        cancel.clicked.connect(self.reject)
        lay.addWidget(cancel, 0, Qt.AlignRight)
        webbrowser.open(url)


class GetIRsTab(QWidget):
    def __init__(self, settings, on_imported, client_factory=src.Tone3000, demo=False):
        super().__init__()
        self.s, self.on_imported = settings, on_imported
        self.client_factory, self.demo = client_factory, demo
        self.work = Worker(self)
        self.catalog: dict = {"packs": []}
        self.tones: list[src.Tone] = []
        self.page = self.pages = 1
        self.t3k = client_factory(settings.t3k_client_id)

        lay = QVBoxLayout(self)
        lay.addWidget(hint(
            "Find free cabinet IRs for guitar and bass. Downloads go into your IR Library, "
            "where you can check them, plan which slot each one goes in, and export them for "
            "the unit. Each pack has its own terms, so check them before sharing files."))
        split = QSplitter(Qt.Vertical)
        split.addWidget(self._packs_box())
        split.addWidget(self._t3k_box())
        split.setSizes([300, 420])
        lay.addWidget(split, 1)
        self.refresh_packs(online=not demo)
        self._t3k_state()

    # --------------------------------------------------------- free packs
    def _packs_box(self):
        box = QGroupBox("Free IR packs")
        lay = QVBoxLayout(box)
        row = QHBoxLayout()
        self.pack_filter = QComboBox()
        for k, label in INSTRUMENTS:
            self.pack_filter.addItem(label, k)
        self.pack_filter.currentIndexChanged.connect(self._fill_packs)
        row.addWidget(QLabel("Show:"))
        row.addWidget(self.pack_filter)
        self.pack_src = hint("")
        row.addWidget(self.pack_src, 1)
        refresh = QPushButton("Update list")
        refresh.clicked.connect(lambda: self.refresh_packs(online=True))
        row.addWidget(refresh)
        lay.addLayout(row)
        self.pack_table = table(["Pack", "Maker", "For", "Cabinets", "Notes"])
        self.pack_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.Interactive)
        self.pack_table.doubleClicked.connect(self.open_pack)
        lay.addWidget(self.pack_table, 1)
        row = QHBoxLayout()
        row.addWidget(hint("Download a pack from the maker's page, then import the .zip here."), 1)
        open_btn = QPushButton("Open download page")
        open_btn.clicked.connect(self.open_pack)
        imp = QPushButton("Import downloaded pack…")
        imp.clicked.connect(self.import_pack)
        row.addWidget(open_btn)
        row.addWidget(imp)
        lay.addLayout(row)
        return box

    def refresh_packs(self, online: bool):
        self.pack_src.setText("Updating…")
        self.work.run(lambda: src.load_catalog(online), self._got_catalog,
                      lambda e: self.pack_src.setText(f"Couldn't load the list: {e}"))

    def _got_catalog(self, res):
        self.catalog, where = res
        self.pack_src.setText({"online": "Latest list from GitHub",
                               "saved copy": "Saved list (offline)",
                               "built-in list": "Built-in list (offline)"}.get(where, ""))
        self._fill_packs()

    def _fill_packs(self):
        packs = src.packs_for(self.catalog, self.pack_filter.currentData())
        self.pack_table.setRowCount(len(packs))
        for r, p in enumerate(packs):
            inst = {"both": "Guitar, bass"}.get(p.get("instrument"), p.get("instrument", "").title())
            for c, text in enumerate([p.get("name", ""), p.get("maker", ""), inst,
                                      p.get("cabs", ""), p.get("notes", "")]):
                it = QTableWidgetItem(text)
                it.setToolTip(text)
                if c == 0:
                    it.setData(Qt.UserRole, p)
                self.pack_table.setItem(r, c, it)
        self.pack_table.setColumnWidth(3, 260)

    def _sel_pack(self):
        r = self.pack_table.currentRow()
        it = self.pack_table.item(r, 0) if r >= 0 else None
        return it.data(Qt.UserRole) if it else None

    def open_pack(self, *_):
        p = self._sel_pack()
        if p and p.get("url", "").startswith(("https://", "http://")):
            webbrowser.open(p["url"])

    def import_pack(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Import IR pack", str(Path.home() / "Downloads"),
            "IR packs (*.zip *.wav);;All files (*)")
        if not path:
            return
        p = self._sel_pack()
        prefix = p["name"] if p else Path(path).stem
        self.work.run(lambda: src.import_archive(path, ir_dir(), prefix),
                      lambda res: self._imported(*res),
                      lambda e: QMessageBox.warning(self, "Import", f"Couldn't import that file:\n{e}"))

    def _imported(self, got, skipped):
        self.on_imported()
        msg = f"Added {len(got)} IR{'s' if len(got) != 1 else ''} to your IR Library."
        if skipped:
            msg += f"\n\nSkipped {len(skipped)}:\n" + "\n".join(skipped[:12]) + \
                   ("\n…" if len(skipped) > 12 else "")
        if got:
            msg += ("\n\nIn the IR Library tab you can check them, give each a slot, "
                    "and export them for the unit.")
        QMessageBox.information(self, "IRs imported", msg)

    # ----------------------------------------------------------- TONE3000
    def _t3k_box(self):
        box = QGroupBox("TONE3000 community library")
        lay = QVBoxLayout(box)
        # key setup
        self.key_row = QWidget()
        kr = QHBoxLayout(self.key_row)
        kr.setContentsMargins(0, 0, 0, 0)
        kr.addWidget(hint(
            'Search thousands of free guitar and bass IRs shared on '
            '<a href="https://www.tone3000.com">TONE3000</a>. First, create a free account and '
            'an app key at <a href="https://www.tone3000.com/api">tone3000.com/api</a>, then '
            "paste the <b>publishable</b> key here (never the secret one)."), 1)
        self.key_edit = QLineEdit(self.s.t3k_client_id)
        self.key_edit.setPlaceholderText("Publishable key")
        self.key_edit.setMinimumWidth(220)
        save = QPushButton("Save key")
        save.clicked.connect(self._save_key)
        kr.addWidget(self.key_edit)
        kr.addWidget(save)
        for l in self.key_row.findChildren(QLabel):
            l.setOpenExternalLinks(True)
        lay.addWidget(self.key_row)
        # account
        acc = QHBoxLayout()
        self.acc_label = QLabel()
        self.sign_btn = QPushButton()
        self.sign_btn.clicked.connect(self._sign_in_out)
        self.key_btn = QPushButton("Change key")
        self.key_btn.clicked.connect(lambda: self.key_row.setVisible(not self.key_row.isVisible()))
        acc.addWidget(self.acc_label, 1)
        acc.addWidget(self.key_btn)
        acc.addWidget(self.sign_btn)
        lay.addLayout(acc)
        # search
        row = QHBoxLayout()
        self.query = QLineEdit()
        self.query.setPlaceholderText("Search, e.g. greenback, 4x12, Ampeg 8x10, V30…")
        self.query.returnPressed.connect(lambda: self.search(1))
        self.inst = QComboBox()
        for k, label in INSTRUMENTS:
            self.inst.addItem(label, k)
        self.search_btn = QPushButton("Search")
        self.search_btn.clicked.connect(lambda: self.search(1))
        self.prev_btn = QPushButton("‹")
        self.next_btn = QPushButton("›")
        self.prev_btn.clicked.connect(lambda: self.search(self.page - 1))
        self.next_btn.clicked.connect(lambda: self.search(self.page + 1))
        self.page_label = QLabel()
        for w in (self.query, self.inst, self.search_btn, self.prev_btn, self.page_label, self.next_btn):
            row.addWidget(w, 1 if w is self.query else 0)
        lay.addLayout(row)
        self.t3k_table = table(["IR set", "Creator", "IRs", "Downloads", "Licence"])
        self.t3k_table.itemSelectionChanged.connect(self._tone_selected)
        self.t3k_table.doubleClicked.connect(self.download_tone)
        lay.addWidget(self.t3k_table, 1)
        self.tone_info = hint("")
        self.tone_info.setTextFormat(Qt.PlainText)
        lay.addWidget(self.tone_info)
        row = QHBoxLayout()
        brand = QLabel('IR search powered by <a href="https://www.tone3000.com"><b>TONE3000</b></a>')
        brand.setOpenExternalLinks(True)
        row.addWidget(brand, 1)
        self.open_btn = QPushButton("Open on TONE3000")
        self.open_btn.clicked.connect(self._open_tone)
        self.dl_btn = QPushButton("Download to IR Library")
        self.dl_btn.clicked.connect(self.download_tone)
        row.addWidget(self.open_btn)
        row.addWidget(self.dl_btn)
        lay.addLayout(row)
        return box

    def _t3k_state(self):
        has_key = bool(self.s.t3k_client_id)
        self.key_row.setVisible(not has_key)
        self.key_btn.setVisible(has_key)
        self.sign_btn.setEnabled(has_key)
        signed = has_key and self.t3k.signed_in
        self.sign_btn.setText("Sign out" if signed else "Sign in to TONE3000")
        self.acc_label.setText(
            "Signed in to TONE3000." if signed else
            "Sign in with your free TONE3000 account to search and download." if has_key else "")
        for w in (self.query, self.inst, self.search_btn):
            w.setEnabled(signed)
        self.prev_btn.setEnabled(signed and self.page > 1)
        self.next_btn.setEnabled(signed and self.page < self.pages)
        self.page_label.setText(f"{self.page}/{self.pages}" if self.tones else "")
        sel = signed and self._sel_tone() is not None
        self.dl_btn.setEnabled(sel)
        self.open_btn.setEnabled(self._sel_tone() is not None)

    def _save_key(self):
        key = self.key_edit.text().strip()
        if key.startswith("t3k_cs_"):
            QMessageBox.warning(self, "TONE3000", "That's the secret key. Paste the publishable "
                                "key instead: the secret one must never go in an app.")
            return
        self.s.t3k_client_id = key
        self.s.save()
        self.t3k = self.client_factory(key)
        self._t3k_state()

    def _sign_in_out(self):
        if self.t3k.signed_in:
            self.t3k.sign_out()
            self.tones = []
            self.t3k_table.setRowCount(0)
            self._t3k_state()
            return
        self.sign_btn.setEnabled(False)
        self.work.run(self.t3k.start_sign_in, self._show_code, self._t3k_fail)

    def _show_code(self, info):
        dlg = SignInDialog(info, self)
        state = {"stop": False}
        interval = max(2, int(info.get("interval") or 5))
        deadline = int(info.get("expires_in") or 600)

        def poll():
            import time
            waited = 0
            gap = interval
            while not state["stop"] and waited < deadline:
                time.sleep(gap)
                waited += gap
                res = self.t3k.poll_sign_in(info["device_code"])
                if res == "ok":
                    return True
                if res == "slow_down":
                    gap += 5
            return False

        def done(ok):
            dlg.accept() if ok else dlg.reject()
            if not ok and not state["stop"]:
                QMessageBox.warning(self, "TONE3000", "The sign-in code expired. Try again.")
            self._t3k_state()

        def fail(e):
            dlg.reject()
            self._t3k_fail(e)

        self.work.run(poll, done, fail)
        if dlg.exec() != QDialog.Accepted:
            state["stop"] = True
        self._t3k_state()

    def _t3k_fail(self, e):
        self._t3k_state()
        self.search_btn.setText("Search")
        QMessageBox.warning(self, "TONE3000", str(e))

    def search(self, page: int):
        if page < 1:
            return
        q, inst = self.query.text(), self.inst.currentData()
        self.search_btn.setEnabled(False)
        self.search_btn.setText("Searching…")
        self.work.run(lambda: (page, self.t3k.search(q, inst, page)), self._got_results, self._t3k_fail)

    def _got_results(self, res):
        page, (tones, pages) = res
        self.page, self.pages, self.tones = page, max(pages, 1), tones
        self.search_btn.setText("Search")
        self.t3k_table.setRowCount(len(tones))
        for r, t in enumerate(tones):
            for c, text in enumerate([t.title, t.creator, str(t.irs or "?"),
                                      f"{t.downloads:,}", t.license.upper()]):
                it = QTableWidgetItem(text)
                if c in (2, 3):
                    it.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                self.t3k_table.setItem(r, c, it)
        self.tone_info.setText("" if tones else "Nothing found. Try fewer or different words.")
        self._t3k_state()

    def _sel_tone(self):
        r = self.t3k_table.currentRow()
        return self.tones[r] if 0 <= r < len(self.tones) else None

    def _tone_selected(self):
        t = self._sel_tone()
        if t:
            lic = src.LICENSES.get(t.license.lower(), t.license)
            desc = t.description[:300] + ("…" if len(t.description) > 300 else "")
            self.tone_info.setText(f"{t.title} by {t.creator}. {desc}\nLicence: {lic}")
        self._t3k_state()

    def _open_tone(self):
        t = self._sel_tone()
        if t:
            webbrowser.open(t.url)

    def download_tone(self, *_):
        t = self._sel_tone()
        if not t or not self.t3k.signed_in:
            return
        self.dl_btn.setEnabled(False)
        self.dl_btn.setText("Downloading…")

        def progress(i, n):
            self.work.call_soon(lambda: self.dl_btn.setText(f"Downloading {i}/{n}…"))

        def done(res):
            self.dl_btn.setText("Download to IR Library")
            self._t3k_state()
            self._imported(*res)

        def fail(e):
            self.dl_btn.setText("Download to IR Library")
            self._t3k_fail(e)

        self.work.run(lambda: self.t3k.download_tone(t, ir_dir(), progress), done, fail)
