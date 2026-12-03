#!/usr/bin/env python3
"""KeyClick — PyQt6 front end.

Pure presentation: everything stateful lives in Controller. Only the UI files
(main.py, pages.py, widgets.py, theme.py) import Qt, so the SwiftUI port
replaces just this layer.
"""
from __future__ import annotations

import os
import signal
import sys
from html import escape
from pathlib import Path

from PyQt6.QtCore import QLockFile, QObject, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QAction, QActionGroup, QKeySequence, QShortcut
from PyQt6.QtNetwork import QLocalServer, QLocalSocket
from PyQt6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QMainWindow,
    QMenu,
    QPushButton,
    QStackedWidget,
    QStyleFactory,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)

import autostart
import logo
import theme
from config import Config, config_path
from controller import Controller
from pages import GeneralPage, LibraryPage, SoundPage, copy_to_clipboard
from widgets import (
    Callout,
    Dot,
    IconLabel,
    LogoButton,
    NavButton,
    SliderControl,
    ToggleSwitch,
    app_icon,
    hotkey_label,
    label,
)

APP_DIR = Path(__file__).resolve().parent
# Sounds live in sounds/ next to the app folder; a PyInstaller build unpacks them into its bundle.
SOUND_ROOT = Path(getattr(sys, "_MEIPASS", APP_DIR.parent)) / "sounds"
# The .deb bundles pure-Python libraries Ubuntu doesn't package (sounddevice).
if (APP_DIR / "vendor").is_dir():
    sys.path.insert(0, str(APP_DIR / "vendor"))
APP_NAME = "KeyClick"
PERMISSION_CMD = "sudo usermod -aG input $USER"


def panel_is_dark() -> bool:
    """GNOME's top bar is dark in both themes; elsewhere follow the system theme."""
    if "GNOME" in os.environ.get("XDG_CURRENT_DESKTOP", "").upper():
        return True
    app = QApplication.instance()
    return bool(app) and theme.system_prefers_dark(app)


def _code(text: str) -> str:
    return f"<span style='font-family:monospace'>{escape(text)}</span>"


class Bridge(QObject):
    """Moves controller notifications (any thread) onto the Qt main thread."""
    changed = pyqtSignal(str)
    key = pyqtSignal(str, bool)


# ------------------------------------------------------------- sidebar ----


class Sidebar(QFrame):
    def __init__(self, c: Controller, parent=None):
        super().__init__(parent, objectName="sidebar")
        self.c = c
        self.setFixedWidth(236)
        col = QVBoxLayout(self)
        col.setContentsMargins(14, 18, 14, 14)
        col.setSpacing(2)

        brand = QHBoxLayout()
        brand.setContentsMargins(6, 0, 0, 0)
        brand.setSpacing(10)
        self.logo = LogoButton()
        self.logo.pressed.connect(lambda: self.c.handle_key("SPACE", True))
        self.logo.released.connect(lambda: self.c.handle_key("SPACE", False))
        logo = self.logo
        brand.addWidget(logo)
        names = QVBoxLayout()
        names.setSpacing(0)
        names.addWidget(label(APP_NAME, "brand"))
        names.addWidget(label("Keyboard sounds", "brandSub"))
        brand.addLayout(names, 1)
        col.addLayout(brand)
        col.addSpacing(22)

        self.nav = QButtonGroup(self, exclusive=True)
        self.nav_buttons = []
        for i, (text, ic) in enumerate((("Library", "library"), ("Sound", "sound"), ("General", "general"))):
            b = NavButton(text, ic, f"Ctrl+{i + 1}")
            self.nav.addButton(b, i)
            self.nav_buttons.append(b)
            col.addWidget(b)
        self.nav_buttons[0].setChecked(True)
        col.addStretch(1)

        # status line
        st = QHBoxLayout()
        st.setContentsMargins(8, 0, 8, 10)
        st.setSpacing(8)
        self.dot = Dot()
        self.status = label("", "small")
        st.addWidget(self.dot, 0, Qt.AlignmentFlag.AlignVCenter)
        st.addWidget(self.status, 1)
        col.addLayout(st)

        # power + volume card
        card = QFrame(objectName="card")
        cv = QVBoxLayout(card)
        cv.setContentsMargins(14, 12, 14, 12)
        cv.setSpacing(8)
        top = QHBoxLayout()
        text = QVBoxLayout()
        text.setSpacing(1)
        self.power_title = label("", "h2")
        self.power_sub = label("", "small")
        text.addWidget(self.power_title)
        text.addWidget(self.power_sub)
        top.addLayout(text, 1)
        self.toggle = ToggleSwitch()
        self.toggle.toggled.connect(self.c.set_enabled)
        top.addWidget(self.toggle, 0, Qt.AlignmentFlag.AlignVCenter)
        cv.addLayout(top)
        sep = QFrame()
        sep.setFixedHeight(1)
        sep.setObjectName("row")
        sep.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        cv.addWidget(sep)
        vol = QHBoxLayout()
        vol.setSpacing(8)
        self.speaker = IconLabel("speaker", "muted", 16)
        vol.addWidget(self.speaker)
        self.volume = SliderControl(0, 100, round(c.config.volume * 100), width=120)
        self.volume.readout.setFixedWidth(34)
        self.volume.valueChanged.connect(lambda v: self.c.set_volume(v / 100))
        vol.addWidget(self.volume, 1)
        cv.addLayout(vol)
        col.addWidget(card)

    def refresh(self):
        cfg = self.c.config
        on = cfg.enabled
        if self.toggle.isChecked() != on:
            self.toggle.blockSignals(True)
            self.toggle.setChecked(on)
            self.toggle.blockSignals(False)
        quiet = on and self.c.in_quiet_hours()
        self.power_title.setText("Quiet hours" if quiet else ("Sounds on" if on else "Muted"))
        self.power_sub.setText(hotkey_label(cfg.mute_hotkey) if cfg.mute_hotkey else "No shortcut set")
        self.power_sub.setToolTip("Toggle sounds from anywhere")
        self.volume.set_value(round(cfg.volume * 100))
        self.logo.muted = not self.c.audible
        self.logo.update()

        devs = self.c.listener.device_names
        if self.c.engine.error:
            self.dot.set_token("danger")
            self.status.setText("Audio output unavailable")
        elif self.c.listener.error:
            self.dot.set_token("warn")
            self.status.setText("In-app typing only")
        elif not self.c.audible:
            self.dot.set_token("subtle")
            self.status.setText(f"Paused · {len(devs)} keyboard{'s' if len(devs) != 1 else ''}")
        else:
            self.dot.set_token("good")
            self.status.setText(f"Listening · {len(devs)} keyboard{'s' if len(devs) != 1 else ''}")
        self.status.setToolTip("\n".join(devs))


# ---------------------------------------------------------- main window ----


class MainWindow(QMainWindow):
    def __init__(self, controller: Controller):
        super().__init__()
        self.c = controller
        self.tray: QSystemTrayIcon | None = None
        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(app_icon())
        self.setMinimumSize(880, 600)
        self.resize(1080, 720)

        root = QWidget(objectName="content")
        self.setCentralWidget(root)
        h = QHBoxLayout(root)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(0)

        self.sidebar = Sidebar(controller)
        h.addWidget(self.sidebar)

        main = QVBoxLayout()
        main.setContentsMargins(0, 0, 0, 0)
        main.setSpacing(0)
        self.callout = Callout()
        self.callout_wrap = QWidget(objectName="content")
        cw = QVBoxLayout(self.callout_wrap)
        cw.setContentsMargins(32, 20, 32, 0)
        cw.addWidget(self.callout)
        self.copy_btn = QPushButton("Copy command")
        self.copy_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.copy_btn.clicked.connect(self._copy_fix)
        self.callout.actions.addWidget(self.copy_btn, 0, Qt.AlignmentFlag.AlignTop)
        self.callout_wrap.hide()
        main.addWidget(self.callout_wrap)

        self.stack = QStackedWidget()
        self.library = LibraryPage(controller)
        self.sound = SoundPage(controller)
        self.general = GeneralPage(controller, APP_DIR / "main.py")
        for p in (self.library, self.sound, self.general):
            self.stack.addWidget(p)
        main.addWidget(self.stack, 1)
        h.addLayout(main, 1)

        self.sidebar.nav.idClicked.connect(self.go)

        for i in range(3):
            QShortcut(QKeySequence(f"Ctrl+{i + 1}"), self, activated=lambda i=i: self.go(i))
        QShortcut(QKeySequence.StandardKey.Find, self, activated=self._focus_search)

        self.refresh_all()
        self.status_timer = QTimer(self, interval=3000, timeout=self.refresh_status)
        self.status_timer.start()

    def go(self, i: int):
        self.stack.setCurrentIndex(i)
        self.sidebar.nav_buttons[i].setChecked(True)

    def _focus_search(self):
        self.go(0)
        self.library.search.setFocus()
        self.library.search.selectAll()

    def _copy_fix(self):
        copy_to_clipboard(PERMISSION_CMD)
        self.copy_btn.setText("Copied ✓")
        QTimer.singleShot(1600, lambda: self.copy_btn.setText("Copy command"))

    # ---- refresh from controller state ----
    def refresh_all(self):
        self.refresh_switch()
        self.refresh_enabled()
        self.refresh_status()

    def refresh_switch(self):
        self.library.refresh_switch()

    def refresh_enabled(self):
        self.sidebar.refresh()
        self.library.refresh_enabled()
        if self.tray:
            self.tray.setIcon(logo.icon(muted=not self.c.audible, on_dark=panel_is_dark()))
            self.tray.setToolTip(f"{APP_NAME} — {self.c.config.switch.capitalize()} · "
                                 f"{'on' if self.c.audible else 'muted'}")

    def refresh_status(self):
        c = self.c
        title, body, fix = "", "", False
        if c.engine.error:
            title = "Audio output isn't working"
            body = escape(c.engine.error) + ("<br>Install the audio backend: " + _code("sudo apt install libportaudio2")
                                             if "PortAudio" in c.engine.error else "")
        elif c.library_error:
            title = "Couldn't load sounds"
            body = escape(c.library_error) + "<br>Choose a different folder in General → Sound library."
        elif c.listener.error and not sys.platform.startswith("linux"):
            title = "KeyClick can only hear typing inside this window"
            body = escape(c.listener.error)
        elif c.listener.error:
            title = "KeyClick can only hear typing inside this window"
            body = ("To play sounds in every app, give your account keyboard access, then log out and "
                    "back in:<br>" + _code(PERMISSION_CMD))
            fix = True
        self.library.tester.forward_keys = bool(c.listener.error)
        self.callout.title.setText(title)
        self.callout.body.setText(body)
        self.copy_btn.setVisible(fix)
        self.callout_wrap.setVisible(bool(title))
        self.sidebar.refresh()
        self.library.refresh_enabled()
        self.general.refresh_status()

    def on_changed(self, what: str):
        if what == "enabled":
            self.refresh_enabled()
        elif what == "switch":
            self.refresh_switch()
            self.refresh_enabled()
        elif what == "favorites":
            self.library.refresh_favorites()
        elif what == "library":
            self.library.build_cards()
            self.general.refresh()
            self.refresh_status()
        elif what == "theme":
            self.general.refresh()
        elif what == "settings":
            self.sidebar.refresh()
            self.sound.refresh()
            self.general.refresh()
            self.refresh_enabled()

    def apply_theme(self):
        self.library.refresh_theme()
        self.refresh_all()
        for w in self.findChildren(QWidget):
            w.update()

    # ---- window behaviour ----
    def bring_forward(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def closeEvent(self, e):
        if self.tray and self.tray.isVisible():
            e.ignore()
            self.hide()
        else:
            e.accept()


# ------------------------------------------------------------------ app ----


def _instance_name() -> str:
    return f"keyclick-{os.getuid()}" if hasattr(os, "getuid") else "keyclick"


def signal_running_instance(hidden: bool) -> bool:
    """If KeyClick is already running, ask it to show its window. True if it answered."""
    sock = QLocalSocket()
    sock.connectToServer(_instance_name())
    if not sock.waitForConnected(300):
        return False
    sock.write(b"noop\n" if hidden else b"show\n")
    sock.waitForBytesWritten(300)
    sock.disconnectFromServer()
    return True


def listen_for_instances(win: MainWindow) -> QLocalServer:
    server = QLocalServer(win)
    QLocalServer.removeServer(_instance_name())  # clear a stale socket after a crash
    server.listen(_instance_name())

    def accept():
        conn = server.nextPendingConnection()
        if conn is None:
            return

        def read():
            if b"show" in bytes(conn.readAll()):
                win.bring_forward()
            conn.disconnectFromServer()

        conn.readyRead.connect(read)

    server.newConnection.connect(accept)
    return server


def build_tray(app: QApplication, win: MainWindow, c: Controller) -> QSystemTrayIcon | None:
    if not QSystemTrayIcon.isSystemTrayAvailable():
        return None
    tray = QSystemTrayIcon(win)
    menu = QMenu()
    state = QAction("", menu, enabled=False)
    enabled = QAction("Sounds on", menu, checkable=True)
    enabled.toggled.connect(c.set_enabled)
    switches = QMenu("Switch", menu)
    show = QAction("Open KeyClick", menu, triggered=win.bring_forward)
    quit_ = QAction("Quit KeyClick", menu, triggered=app.quit)

    def rebuild():
        hk = hotkey_label(c.config.mute_hotkey)
        state.setText(f"{c.config.switch.capitalize()}  ·  {'playing' if c.audible else 'muted'}")
        enabled.blockSignals(True)
        enabled.setChecked(c.config.enabled)
        enabled.blockSignals(False)
        enabled.setText(f"Sounds on\t{hk}" if c.config.mute_hotkey else "Sounds on")
        switches.clear()
        group = QActionGroup(switches)
        favs = [n for n in c.switch_names if n in c.config.favorites]
        sections = ([("Favorites", favs)] if favs else []) + [("All switches", c.switch_names)]
        for title, names in sections:
            switches.addSection(title)
            for n in names:
                a = QAction(n.capitalize(), switches, checkable=True, checked=n == c.config.switch)
                a.triggered.connect(lambda _=False, n=n: c.set_switch(n))
                group.addAction(a)
                switches.addAction(a)

    menu.aboutToShow.connect(rebuild)
    for item in (show, None, state, enabled, switches, None, quit_):
        if item is None:
            menu.addSeparator()
        elif isinstance(item, QMenu):
            menu.addMenu(item)
        else:
            menu.addAction(item)
    rebuild()
    tray.setContextMenu(menu)
    tray.activated.connect(
        lambda reason: win.bring_forward() if reason == QSystemTrayIcon.ActivationReason.Trigger else None
    )
    tray._menu = menu  # QSystemTrayIcon does not take ownership of the menu
    win.tray = tray
    win.refresh_enabled()
    tray.show()
    return tray


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setDesktopFileName("keyclick")
    app.setStyle(QStyleFactory.create("Fusion"))
    app.setQuitOnLastWindowClosed(False)
    app.setFont(theme.pick_font())
    app.setWindowIcon(app_icon())

    hidden = "--hidden" in sys.argv  # only the login autostart passes this
    if signal_running_instance(hidden):
        return 0

    cfg_path = config_path()
    cfg_path.parent.mkdir(parents=True, exist_ok=True)
    lock = QLockFile(str(cfg_path.with_name("keyclick.lock")))
    if not lock.tryLock(100):
        print("KeyClick is already running.", file=sys.stderr)
        return 1

    autostart.integrate(APP_DIR / "main.py", logo.svg())
    config = Config.load()
    # Launch at login is on by default. Apply it once, so turning it off later sticks.
    if not config.login_default_applied and autostart.supported():
        autostart.set_enabled(True, APP_DIR / "main.py")
        config.login_default_applied = True
        config.save()
    controller = Controller(config, APP_DIR, SOUND_ROOT)
    controller.start()

    def set_theme():
        mode = controller.config.theme
        dark = theme.system_prefers_dark(app) if mode == "system" else mode == "dark"
        theme.use_theme("dark" if dark else "light")
        app.setPalette(theme.palette())
        app.setStyleSheet(theme.stylesheet())

    set_theme()
    win = MainWindow(controller)
    tray = build_tray(app, win, controller)

    def apply_theme():
        set_theme()
        win.apply_theme()

    # Follow GNOME light/dark changes (Qt signal where supported, plus a cheap poll).
    if hasattr(app.styleHints(), "colorSchemeChanged"):  # Qt 6.5+
        app.styleHints().colorSchemeChanged.connect(lambda _: apply_theme())
    last_dark = [theme.system_prefers_dark(app)]

    def poll_theme():
        if controller.config.theme != "system":
            return
        d = theme.system_prefers_dark(app)
        if d != last_dark[0]:
            last_dark[0] = d
            apply_theme()

    QTimer(app, interval=5000, timeout=poll_theme).start()

    # Controller → UI (thread-safe via queued signals), plus debounced config save.
    bridge = Bridge()
    save_timer = QTimer(app, singleShot=True, interval=500, timeout=controller.config.save)

    def on_changed(what: str):
        if what == "theme":
            apply_theme()
        win.on_changed(what)
        save_timer.start()

    bridge.changed.connect(on_changed)
    def on_key(name: str, pressed: bool):
        if win.isVisible():
            win.library.keyboard.key_event(name, pressed)
            win.sidebar.logo.key_event(pressed)

    bridge.key.connect(on_key)
    controller.add_observer(bridge.changed.emit)
    controller.add_key_observer(bridge.key.emit)

    app.aboutToQuit.connect(controller.shutdown)

    # Ctrl+C / kill quit cleanly (and save). Qt's event loop starves Python's
    # signal handling, so a no-op timer gives the interpreter a chance to run.
    signal.signal(signal.SIGINT, lambda *_: app.quit())
    signal.signal(signal.SIGTERM, lambda *_: app.quit())
    QTimer(app, interval=250, timeout=lambda: None).start()

    if sys.platform == "darwin":
        app.applicationStateChanged.connect(
            lambda st: win.bring_forward()
            if st == Qt.ApplicationState.ApplicationActive and not win.isVisible() else None)

    server = listen_for_instances(win)  # noqa: F841 — kept alive for the app's lifetime

    # Opening the app always shows the window; only the login start stays in the tray.
    if not hidden or tray is None:
        win.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
