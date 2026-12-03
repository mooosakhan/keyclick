# PyInstaller recipe for the Windows (.exe folder) and macOS (.app) builds.
# Used by packaging/windows/build.ps1 and packaging/macos/build.sh; run it on
# the platform you are building for (PyInstaller does not cross-compile).
import os
import sys
from pathlib import Path

ROOT = Path(SPECPATH).parent          # repo root: app/, sounds/
APP = ROOT / "app"
BUILD = Path(SPECPATH) / "build"      # icons from make_icons.py
VERSION = os.environ.get("KEYCLICK_VERSION", "1.0.3")
MAC = sys.platform == "darwin"

# pynput picks its backend at runtime, so name it explicitly.
backend = "darwin" if MAC else "win32"

a = Analysis(
    [str(APP / "main.py")],
    pathex=[str(APP)],
    datas=[(str(ROOT / "sounds" / "wavtrim"), "sounds/wavtrim"), (str(ROOT / "sounds" / "wavrel"), "sounds/wavrel")],
    hiddenimports=[f"pynput.keyboard._{backend}", f"pynput.mouse._{backend}"],
    excludes=["evdev", "tkinter"],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name="KeyClick",
    console=False,
    icon=str(BUILD / ("keyclick.icns" if MAC else "keyclick.ico")),
)
coll = COLLECT(exe, a.binaries, a.datas, name="KeyClick")

if MAC:
    app = BUNDLE(
        coll,
        name="KeyClick.app",
        icon=str(BUILD / "keyclick.icns"),
        bundle_identifier="app.keyclick.KeyClick",
        info_plist={
            "CFBundleName": "KeyClick",
            "CFBundleDisplayName": "KeyClick",
            "CFBundleShortVersionString": VERSION,
            "CFBundleVersion": VERSION,
            "LSMinimumSystemVersion": "11.0",
            "NSHighResolutionCapable": True,
            "NSHumanReadableCopyright": "© 2026 KeyClick",
        },
    )
