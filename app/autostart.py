"""Desktop integration: launch-at-login on Linux, Windows and macOS, plus the
Linux app launcher and icon.

Linux: Wayland compositors (GNOME included) ignore window icons set by the
app; the dock and Alt+Tab look up a .desktop file whose name matches the app
id ("keyclick") and use the icon it names. So we install one, plus the icon.
Windows: a value under HKCU\\...\\Run. macOS: a LaunchAgent in ~/Library.
"""
from __future__ import annotations

import os
import plistlib
import shlex
import subprocess
import sys
from pathlib import Path

APP_ID = "keyclick"
SYSTEM_PREFIXES = ("/usr/", "/opt/")
FROZEN = getattr(sys, "frozen", False)  # a PyInstaller build (.exe / .app)
_WIN_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
_MAC_LABEL = "app.keyclick.KeyClick"


def system_installed(main_script: Path) -> bool:
    """True for the .deb install, which ships its own launcher, icon and `keyclick` command."""
    return str(Path(main_script).resolve()).startswith(SYSTEM_PREFIXES)


def _argv(main_script: Path, *extra: str) -> list[str]:
    """The command that starts this copy of KeyClick."""
    if FROZEN:
        return [sys.executable, *extra]
    if system_installed(main_script):
        return [APP_ID, *extra]
    return [sys.executable, str(main_script), *extra]


def supported() -> bool:
    return sys.platform.startswith("linux") or sys.platform in ("win32", "darwin")


# ------------------------------------------------------------------ Linux ----

def _config_home() -> Path:
    return Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))


def _data_home() -> Path:
    return Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))


def _desktop_file() -> Path:
    return _config_home() / "autostart" / f"{APP_ID}.desktop"


def _launcher_file() -> Path:
    return _data_home() / "applications" / f"{APP_ID}.desktop"


def _icon_file() -> Path:
    return _data_home() / "icons" / "hicolor" / "scalable" / "apps" / f"{APP_ID}.svg"


def _entry(main_script: Path, *extra: str, autostart: bool = False) -> str:
    cmd = " ".join(shlex.quote(a) for a in _argv(main_script, *extra))
    return (
        "[Desktop Entry]\n"
        "Type=Application\n"
        "Name=KeyClick\n"
        "Comment=Mechanical keyboard sounds\n"
        f"Exec={cmd}\n"
        f"Icon={APP_ID}\n"
        f"StartupWMClass={APP_ID}\n"
        "Categories=Utility;\n"
        "Keywords=keyboard;sound;mechanical;typing;\n"
        + ("X-GNOME-Autostart-enabled=true\nNoDisplay=true\n" if autostart else "")
    )


def _write_if_changed(path: Path, text: str) -> None:
    try:
        if path.read_text() == text:
            return
    except OSError:
        pass
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def integrate(main_script: Path, icon_svg: str) -> None:
    """Linux: install the icon and app launcher (idempotent; called on every start)."""
    if not sys.platform.startswith("linux"):
        return
    try:
        if system_installed(main_script):
            # The package ships these; a per-user copy (from a .tar.gz install)
            # would shadow it and launch the old copy from the app grid.
            _launcher_file().unlink(missing_ok=True)
            _icon_file().unlink(missing_ok=True)
        else:
            _write_if_changed(_icon_file(), icon_svg)
            _write_if_changed(_launcher_file(), _entry(main_script))
        if is_enabled():  # refresh older login entries that used a generic icon
            _write_if_changed(_desktop_file(), _entry(main_script, "--hidden", autostart=True))
    except OSError as e:
        print(f"desktop integration skipped: {e}", file=sys.stderr)


# --------------------------------------------------------------- Windows ----

def _win_get() -> str | None:
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _WIN_RUN_KEY) as k:
            return winreg.QueryValueEx(k, "KeyClick")[0]
    except OSError:
        return None


def _win_set(on: bool, main_script: Path) -> None:
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _WIN_RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
        if on:
            cmd = subprocess.list2cmdline(_argv(main_script, "--hidden"))
            winreg.SetValueEx(k, "KeyClick", 0, winreg.REG_SZ, cmd)
        else:
            try:
                winreg.DeleteValue(k, "KeyClick")
            except FileNotFoundError:
                pass


# ----------------------------------------------------------------- macOS ----

def _mac_agent() -> Path:
    return Path.home() / "Library" / "LaunchAgents" / f"{_MAC_LABEL}.plist"


def _mac_set(on: bool, main_script: Path) -> None:
    f = _mac_agent()
    if not on:
        f.unlink(missing_ok=True)
        return
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_bytes(plistlib.dumps({
        "Label": _MAC_LABEL,
        "ProgramArguments": _argv(main_script, "--hidden"),
        "RunAtLoad": True,
        "ProcessType": "Interactive",
    }))


# ---------------------------------------------------------------- public ----

def is_enabled() -> bool:
    if sys.platform == "win32":
        return _win_get() is not None
    if sys.platform == "darwin":
        return _mac_agent().exists()
    return supported() and _desktop_file().exists()


def set_enabled(on: bool, main_script: Path) -> None:
    if sys.platform == "win32":
        return _win_set(on, main_script)
    if sys.platform == "darwin":
        return _mac_set(on, main_script)
    f = _desktop_file()
    if not on:
        f.unlink(missing_ok=True)
        return
    _write_if_changed(f, _entry(main_script, "--hidden", autostart=True))
