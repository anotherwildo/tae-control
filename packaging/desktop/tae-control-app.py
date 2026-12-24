"""Starts TAE Control in the packaged macOS and Windows apps."""
import os
import sys

if sys.platform == "darwin":
    # the Python inside the app has no list of trusted websites of its own on a
    # Mac, and Get IRs needs one
    import certifi
    os.environ.setdefault("SSL_CERT_FILE", certifi.where())


def selftest() -> int:
    """`"TAE Control" --selftest [log file]`: check that everything the app needs is in
    the package, with the simulated unit (the build runs this; it needs no MIDI gear
    or screen). A Windows app has no console, so what it finds can go in a file."""
    import faulthandler
    import ssl
    import tempfile
    import time
    from pathlib import Path
    log = open(sys.argv[2], "w", encoding="utf-8", buffering=1) if len(sys.argv) > 2 else sys.stdout
    if log:
        faulthandler.enable(log)

    def say(text):
        if log:
            print(text, file=log, flush=True)
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    os.environ["XDG_CONFIG_HOME"] = os.environ["XDG_DATA_HOME"] = tempfile.mkdtemp()
    import numpy as np
    from PySide6.QtCore import qInstallMessageHandler
    from PySide6.QtWidgets import QApplication
    from taecontrol import __version__, gui, irlib, irsources, tutor
    from taecontrol.demo import DemoMidi
    from taecontrol.midi_portable import Midi
    from taecontrol.model import Settings
    from taecontrol.support import IMAGE
    qInstallMessageHandler(lambda _kind, _where, text: say(f"Qt: {text}"))
    app = QApplication([])
    icon = gui.app_icon().pixmap(64, 64)
    midi = Midi()
    say(f"MIDI ports: {[p.name for p in midi.list_ports()]}")
    midi.close()
    win = gui.MainWindow(DemoMidi(), Settings(), demo=True)
    win.show()
    win.connect_editor()
    end = time.monotonic() + 20
    while win.session.state != "ready" and time.monotonic() < end:
        app.processEvents()
        time.sleep(0.005)
    wav = Path(os.environ["XDG_DATA_HOME"]) / "test.wav"
    irlib.write_wav24(wav, np.ones((100, 1)) * 0.5, 48000)
    where = ""
    try:
        packs, where = irsources.load_catalog(online=True)
        say(f"IR packs: {len(packs['packs'])} ({where})")
    except Exception as e:  # noqa: BLE001
        packs = {}
        say(f"IR packs: {e}")
    checks = {"icon": not icon.isNull() and icon.toImage().pixelColor(32, 58).alpha() > 0,
              "support image": IMAGE.is_file(),
              "manual": bool(tutor.find_docs("taecontrol", "tae-control")),
              "editor": win.session.state == "ready" and win.session.rig_names[0] == "CLEAN PLEXI",
              "IR files": irlib.read_wav(wav).frames == 100,
              "IR packs": bool(packs.get("packs")),
              "secure websites": ssl.create_default_context().cert_store_stats()["x509_ca"] > 0
              or where == "online"}
    win.close()
    app.aboutToQuit.emit()           # waits for the tutor's check
    bad = [k for k, ok in checks.items() if not ok]
    say(f"Ouroboros TAE Control {__version__}: " + (f"FAILED: {', '.join(bad)}" if bad else "all good"))
    return 1 if bad else 0


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    from taecontrol.gui import main
    sys.exit(main())
