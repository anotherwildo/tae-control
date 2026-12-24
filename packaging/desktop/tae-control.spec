# PyInstaller spec for macOS (TAE Control.app) and Windows (TAE Control\TAE Control.exe).
# Built by .github/workflows/desktop.yml:  pyinstaller packaging/desktop/tae-control.spec
import os
import re
import sys

root = os.path.abspath(os.path.join(SPECPATH, "..", ".."))
version = re.search(r'^version = "([^"]+)"', open(os.path.join(root, "pyproject.toml"),
                                                  encoding="utf-8").read(), re.M).group(1)
mac = sys.platform == "darwin"
icon = os.path.join(root, "build", "tae-control.icns" if mac else "tae-control.ico")

a = Analysis(
    [os.path.join(SPECPATH, "tae-control-app.py")],
    pathex=[root],
    datas=[(os.path.join(root, "taecontrol", d), "taecontrol/" + d)
           for d in ("icons", "support", "data")]
    # the tutor's manual (taecontrol/help has a link to it, which Windows can't follow)
    + [(os.path.join(root, "README.md"), "taecontrol/help")],
    # PySide6.QtSvg: Qt needs it to show the SVG icon
    hiddenimports=["rtmidi", "PySide6.QtSvg", "taecontrol.midi_portable", "taecontrol.capture"]
    + (["certifi"] if mac else []),
    excludes=["tkinter", "alsa_midi", "PIL", "pytest"],
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="Ouroboros TAE Control", console=False,
          icon=icon if os.path.exists(icon) else None)
coll = COLLECT(exe, a.binaries, a.datas, name="Ouroboros TAE Control")
if mac:
    app = BUNDLE(
        coll,
        name="Ouroboros TAE Control.app",
        icon=icon if os.path.exists(icon) else None,
        bundle_identifier="net.williammaitland.tae-control",
        version=version,
        info_plist={
            "CFBundleName": "Ouroboros TAE Control",
            "CFBundleDisplayName": "Ouroboros TAE Control",
            "CFBundleShortVersionString": version,
            "CFBundleVersion": version,
            "NSHighResolutionCapable": True,
            "LSApplicationCategoryType": "public.app-category.music",
        },
    )
