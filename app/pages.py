"""The three main screens: Library, Sound and General."""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PyQt6.QtCore import Qt, QTime, QTimer, QUrl
from PyQt6.QtGui import QDesktopServices, QKeyEvent
from PyQt6.QtWidgets import (
    QApplication,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QTimeEdit,
    QVBoxLayout,
    QWidget,
)

import autostart
import switches
import updates
from config import Config, config_path
from controller import Controller
from widgets import (
    CardGrid,
    Dot,
    HotkeyButton,
    KeyboardView,
    SearchField,
    Segmented,
    SettingsCard,
    SettingsGroup,
    SliderControl,
    SwitchCap,
    SwitchPanel,
    ToggleSwitch,
    Waveform,
    icon,
    label,
)

# ------------------------------------------------------------ helpers ----

_QT_KEY_NAMES = {
    Qt.Key.Key_Space: "SPACE", Qt.Key.Key_Return: "ENTER", Qt.Key.Key_Enter: "ENTER",
    Qt.Key.Key_Backspace: "BACKSPACE", Qt.Key.Key_Tab: "TAB", Qt.Key.Key_Escape: "ESC",
    Qt.Key.Key_Shift: "LEFTSHIFT", Qt.Key.Key_Control: "LEFTCTRL", Qt.Key.Key_Alt: "LEFTALT",
    Qt.Key.Key_Comma: "COMMA", Qt.Key.Key_Period: "DOT", Qt.Key.Key_Slash: "SLASH",
    Qt.Key.Key_Semicolon: "SEMICOLON", Qt.Key.Key_Apostrophe: "APOSTROPHE",
    Qt.Key.Key_Minus: "MINUS", Qt.Key.Key_Equal: "EQUAL", Qt.Key.Key_Left: "LEFT",
    Qt.Key.Key_Right: "RIGHT", Qt.Key.Key_Up: "UP", Qt.Key.Key_Down: "DOWN",
    Qt.Key.Key_BracketLeft: "LEFTBRACE", Qt.Key.Key_BracketRight: "RIGHTBRACE",
    Qt.Key.Key_Backslash: "BACKSLASH", Qt.Key.Key_QuoteLeft: "GRAVE", Qt.Key.Key_CapsLock: "CAPSLOCK",
}
_QT_KEY_NAMES = {k.value: v for k, v in _QT_KEY_NAMES.items()}


def qt_key_name(e: QKeyEvent) -> str:
    k = e.key()
    if Qt.Key.Key_A.value <= k <= Qt.Key.Key_Z.value or Qt.Key.Key_0.value <= k <= Qt.Key.Key_9.value:
        return chr(k)
    if Qt.Key.Key_F1.value <= k <= Qt.Key.Key_F12.value:
        return f"F{k - Qt.Key.Key_F1.value + 1}"
    return _QT_KEY_NAMES.get(k, "")


def waveform_peaks(buf: np.ndarray, bars: int = 60) -> list[float]:
    """Peak envelope of a sound, normalised and lightly compressed for display."""
    if buf is None or len(buf) < bars:
        return []
    chunks = np.array_split(np.abs(buf), bars)
    peaks = np.array([c.max() for c in chunks])
    top = peaks.max() or 1.0
    return [float(v) for v in np.sqrt(peaks / top)]


def scroll(inner: QWidget) -> QScrollArea:
    sa = QScrollArea()
    sa.setWidgetResizable(True)
    sa.setFrameShape(QFrame.Shape.NoFrame)
    sa.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    sa.setWidget(inner)
    sa.viewport().setAutoFillBackground(False)
    return sa


class TestField(QLineEdit):
    """When system-wide capture works, typing here is already heard through the
    listener. Otherwise this forwards its own key events so you can still test."""

    def __init__(self, controller: Controller):
        super().__init__(objectName="tester", placeholderText="Type here to hear it")
        self.controller = controller
        self.forward_keys = False

    def _forward(self, e: QKeyEvent, pressed: bool):
        if self.forward_keys and not e.isAutoRepeat():
            name = qt_key_name(e)
            if name:
                self.controller.handle_key(name, pressed)

    def keyPressEvent(self, e):
        self._forward(e, True)
        super().keyPressEvent(e)

    def keyReleaseEvent(self, e):
        self._forward(e, False)
        super().keyReleaseEvent(e)


class Page(QWidget):
    """Scrollable page with consistent margins and max content width."""

    def __init__(self, max_width: int = 900):
        super().__init__(objectName="content")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        inner = QWidget(objectName="scrollInner")
        wrap = QHBoxLayout(inner)
        wrap.setContentsMargins(24, 8, 24, 24)
        body = QWidget(objectName="scrollInner")
        body.setMaximumWidth(max_width)
        body.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        wrap.addStretch(1)
        wrap.addWidget(body, 1000, Qt.AlignmentFlag.AlignTop)
        wrap.addStretch(1)
        self.body = QVBoxLayout(body)
        self.body.setContentsMargins(0, 0, 0, 0)
        self.body.setSpacing(0)
        outer.addWidget(scroll(inner))


# ------------------------------------------------------------- library ----


class LibraryPage(QWidget):
    def __init__(self, c: Controller):
        super().__init__(objectName="content")
        self.c = c
        self.filter = "all"
        self.cards: dict[str, SwitchCap] = {}
        self.hz: dict[str, float] = {}

        col = QVBoxLayout(self)
        col.setContentsMargins(24, 8, 24, 0)
        col.setSpacing(16)

        # the active switch, on a panel in its own colour
        self.panel = SwitchPanel()
        self.panel.setFixedHeight(244)
        h = QHBoxLayout(self.panel)
        h.setContentsMargins(26, 20, 18, 20)
        h.setSpacing(24)
        left = QVBoxLayout()
        left.setSpacing(2)
        self.now_name = label("", "panelTitle")
        left.addWidget(self.now_name)
        self.now_meta = label("", "panelText", wrap=True)
        left.addWidget(self.now_meta)
        left.addStretch(1)
        self.tester = TestField(c)
        left.addWidget(self.tester)
        left.addSpacing(16)
        btns = QHBoxLayout()
        btns.setSpacing(8)
        self.preview_btn = QPushButton(" Play", objectName="panelPrimary")
        self.preview_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.preview_btn.clicked.connect(lambda: self.c.preview())
        self.fav_btn = QPushButton(objectName="panelBtn")
        self.fav_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.fav_btn.clicked.connect(lambda: self.c.toggle_favorite(self.c.config.switch))
        btns.addWidget(self.preview_btn)
        btns.addWidget(self.fav_btn)
        btns.addStretch(1)
        left.addLayout(btns)
        h.addLayout(left, 5)
        self.keyboard = KeyboardView()
        h.addWidget(self.keyboard, 8)
        col.addWidget(self.panel)

        # filter row
        frow = QHBoxLayout()
        frow.setSpacing(10)
        self.seg = Segmented([("All", "all"), ("Favorites", "fav")])
        self.seg.set_value("all")
        self.seg.changed.connect(self._set_filter)
        frow.addWidget(self.seg)
        self.sort = Segmented([("Deep to bright", "tone"), ("A to Z", "name")])
        self.sort.set_value(c.config.library_sort)
        self.sort.changed.connect(self._set_sort)
        frow.addWidget(self.sort)
        frow.addStretch(1)
        self.count = label("", "small")
        frow.addWidget(self.count)
        self.search = SearchField("Search switches")
        self.search.setFixedWidth(210)
        self.search.textChanged.connect(self.apply_filter)
        frow.addWidget(self.search)
        col.addLayout(frow)

        # the tray of keycaps
        tray = QWidget(objectName="scrollInner")
        tcol = QVBoxLayout(tray)
        tcol.setContentsMargins(0, 0, 0, 0)
        self.empty = label("", "sub")
        self.empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty.setContentsMargins(0, 40, 0, 40)
        tcol.addWidget(self.empty)
        self.grid = CardGrid()
        tcol.addWidget(self.grid)
        tcol.addStretch(1)
        self.scroll = scroll(tray)
        col.addWidget(self.scroll, 1)

        self.build_cards()

    def build_cards(self):
        cards = []
        self.cards = {}
        self.hz = {n: switches.pitch_hz(self.c.library.get(n).press) for n in self.c.switch_names}
        for name in self.c.switch_names:
            s = self.c.library.get(name)
            card = SwitchCap(name, len(s.press), bool(s.release), switches.tone_word(self.hz[name]))
            card.clicked.connect(lambda _=False, n=name: self.c.set_switch(n))
            card.favorite_clicked.connect(self.c.toggle_favorite)
            card.preview_clicked.connect(self.c.preview)
            cards.append(card)
            self.cards[name] = card
        self.grid.set_cards(cards)
        self.refresh_switch()

    def _set_sort(self, mode):
        self.c.config.library_sort = mode
        self.c.config.save()
        self.apply_filter()
        QTimer.singleShot(0, self.reveal_active)

    def showEvent(self, e):
        super().showEvent(e)
        QTimer.singleShot(0, self.reveal_active)

    def reveal_active(self):
        card = self.cards.get(self.c.config.switch)
        if card and card.isVisible():
            self.scroll.ensureWidgetVisible(card, 0, 24)

    def _set_filter(self, f):
        self.filter = f
        self.apply_filter()

    def apply_filter(self):
        q = self.search.text().strip().lower()
        favs = set(self.c.config.favorites)
        shown = [card for name, card in self.cards.items()
                 if (q in name.lower() or q in card.title.lower()) and (self.filter == "all" or name in favs)]
        by_tone = self.c.config.library_sort == "tone"
        shown.sort(key=lambda card: self.hz[card.name] if by_tone else card.title.lower())
        if shown != self.grid.visible_cards:
            self.grid.show_only(shown)
            self.scroll.verticalScrollBar().setValue(0)
        total = len(self.cards)
        self.count.setText(f"{len(shown)} of {total}" if q else "")
        if shown:
            self.empty.hide()
        else:
            self.empty.setText(
                f"No switches match “{self.search.text().strip()}”." if q else
                "No favorites yet.\nHover a switch and click its star to keep it here."
            )
            self.empty.show()

    def refresh_switch(self):
        name = self.c.config.switch
        s = self.c.library.get(name)
        title = switches.nice_name(name) if s else "No sounds loaded"
        self.now_name.setText(title)
        # Long names step down a size so they never push the keyboard aside.
        self.now_name.setStyleSheet(f"font-size: {40 if len(title) <= 9 else 32 if len(title) <= 12 else 26}px;")
        if s:
            takes = f"{len(s.press)} take{'s' if len(s.press) != 1 else ''}"
            self.now_meta.setText(f"{switches.tone_word(self.hz[name])}, {takes}"
                                  + (" with release" if s.release else ", no release sound"))
        for n, card in self.cards.items():
            if card.active != (n == name):
                card.set_active(n == name)
        self.refresh_favorites()

    def refresh_favorites(self):
        favs = set(self.c.config.favorites)
        for n, card in self.cards.items():
            if card.favorite != (n in favs):
                card.favorite = n in favs
                card.update()
        is_fav = self.c.config.switch in favs
        self.fav_btn.setText(" Favorited" if is_fav else " Favorite")
        self.fav_btn.setIcon(icon("star_on" if is_fav else "star", "cap_ink", 14))
        self.seg.set_label("fav", f"Favorites  {len(favs)}" if favs else "Favorites")
        self.seg.set_label("all", f"All  {len(self.cards)}")
        self.apply_filter()

    def refresh_enabled(self):
        self.keyboard.muted = not self.c.audible
        self.keyboard.update()

    def refresh_theme(self):
        self.panel.refresh_color()
        self.refresh_favorites()
        self.preview_btn.setIcon(icon("play", "cap", 14))


# --------------------------------------------------------------- sound ----


LATENCIES = [("Lowest", 128), ("Low", 256), ("Balanced", 512), ("Safe", 1024)]


class SoundPage(Page):
    def __init__(self, c: Controller):
        super().__init__()
        self.c = c
        cfg = c.config
        self.panel = SwitchPanel()
        h = QHBoxLayout(self.panel)
        h.setContentsMargins(26, 18, 26, 18)
        h.setSpacing(28)
        left = QVBoxLayout()
        left.setSpacing(12)
        self.panel_name = label("", "panelTitle")
        self.panel_name.setStyleSheet("font-size: 26px;")
        left.addWidget(self.panel_name)
        self.play_btn = QPushButton(" Play", objectName="panelPrimary")
        self.play_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.play_btn.clicked.connect(lambda: self.c.preview())
        left.addWidget(self.play_btn, 0, Qt.AlignmentFlag.AlignLeft)
        left.addStretch(1)
        box = QWidget()
        box.setFixedWidth(164)
        left.setContentsMargins(0, 0, 0, 0)
        box.setLayout(left)
        h.addWidget(box)
        self.wave = Waveform()
        h.addWidget(self.wave, 1)
        self.body.addWidget(self.panel)
        self.body.addSpacing(24)

        out = SettingsCard()
        self.volume = SliderControl(0, 100, round(cfg.volume * 100))
        self.volume.valueChanged.connect(lambda v: self.c.set_volume(v / 100))
        out.add("Volume", "Master level for all keyboard sounds.", self.volume)
        self.width_ = SliderControl(0, 100, round(cfg.pan_width * 100))
        self.width_.valueChanged.connect(lambda v: self.c.set_pan_width(v / 100))
        out.add("Stereo width", "Places each key where it sits on the keyboard, left to right. 0% is mono.",
                self.width_)
        self.body.addWidget(SettingsGroup("Output", "Changes apply as you type.", out))

        ch = SettingsCard()
        self.release = ToggleSwitch()
        self.release.setChecked(cfg.release_enabled)
        self.release.toggled.connect(lambda on: self._set(release_enabled=on))
        ch.add("Release sounds", "Play the upstroke when a key is let go.", self.release)
        self.release_vol = SliderControl(0, 100, round(cfg.release_volume * 100))
        self.release_vol.valueChanged.connect(lambda v: self._set(release_volume=v / 100))
        self.release_row = ch.add("Release volume", "Relative to the keypress.", self.release_vol)
        self.vary = ToggleSwitch()
        self.vary.setChecked(cfg.randomize_variations)
        self.vary.toggled.connect(lambda on: self._set(randomize_variations=on))
        ch.add("Vary each keystroke", "Rotate between the recorded takes so repeats don't sound robotic.",
               self.vary)
        self.pitch = SliderControl(0, 100, round(cfg.pitch_random_pct * 10), fmt=lambda v: f"±{v / 10:.1f}%")
        self.pitch.valueChanged.connect(lambda v: self._set(pitch_random_pct=v / 10))
        ch.add("Pitch variation", "Tiny random pitch shifts keep fast typing natural.", self.pitch)
        self.body.addWidget(SettingsGroup("Character", "What keeps fast typing from sounding looped.", ch))

        perf = SettingsCard()
        self.latency = Segmented(LATENCIES)
        self.latency.changed.connect(lambda v: self._set(buffer_frames=v))
        perf.add("Latency", "Lower is snappier. Choose a higher setting if you hear crackles.", self.latency)
        self.body.addWidget(SettingsGroup("Performance", "", perf))

        foot = QHBoxLayout()
        foot.setContentsMargins(0, 0, 0, 0)
        foot.addStretch(1)
        reset = QPushButton("Restore defaults", objectName="ghost")
        reset.setCursor(Qt.CursorShape.PointingHandCursor)
        reset.clicked.connect(self._reset)
        foot.addWidget(reset)
        self.body.addLayout(foot)
        self.body.addStretch(1)
        self.refresh()

    def _set(self, **kw):
        self.c.update_sound_settings(**kw)
        self.refresh()

    def _reset(self):
        d = Config()
        self.c.set_volume(d.volume)
        self.c.set_pan_width(d.pan_width)
        self.c.update_sound_settings(
            release_enabled=d.release_enabled, release_volume=d.release_volume,
            randomize_variations=d.randomize_variations, pitch_random_pct=d.pitch_random_pct,
            buffer_frames=d.buffer_frames,
        )
        self.refresh()

    def refresh(self):
        cfg = self.c.config
        self.volume.set_value(round(cfg.volume * 100))
        self.width_.set_value(round(cfg.pan_width * 100))
        for w, v in ((self.release, cfg.release_enabled), (self.vary, cfg.randomize_variations)):
            if w.isChecked() != v:
                w.blockSignals(True)
                w.setChecked(v)
                w.blockSignals(False)
        self.release_vol.set_value(round(cfg.release_volume * 100))
        self.release_row.setEnabled(cfg.release_enabled)
        self.pitch.set_value(round(cfg.pitch_random_pct * 10))
        self.refresh_switch()
        nearest = min((v for _, v in LATENCIES), key=lambda v: abs(v - cfg.buffer_frames))
        self.latency.set_value(nearest)


    def refresh_switch(self):
        cfg = self.c.config
        s = self.c.library.get(cfg.switch)
        self.panel_name.setText(switches.nice_name(cfg.switch) if s else "No sounds")
        self.wave.press = waveform_peaks(s.press[0]) if s and s.press else []
        self.wave.release = waveform_peaks(s.release[0]) if s and s.release else []
        self.wave.release_level = cfg.release_volume if cfg.release_enabled else 0.0
        self.wave.update()

    def refresh_theme(self):
        self.panel.refresh_color()
        self.play_btn.setIcon(icon("play", "cap", 14))


# ------------------------------------------------------------- general ----


class GeneralPage(Page):
    def __init__(self, c: Controller, main_script: Path):
        super().__init__()
        self.c = c
        self.main_script = main_script
        cfg = c.config
        # appearance
        ap = SettingsCard()
        self.theme = Segmented([("System", "system"), ("Light", "light"), ("Dark", "dark")])
        self.theme.set_value(cfg.theme)
        self.theme.changed.connect(self.c.set_theme)
        ap.add("Theme", "Follow your system, or always use light or dark.", self.theme)
        self.body.addWidget(SettingsGroup("Appearance", "The accent comes from your switch.", ap))

        # shortcut
        sc = SettingsCard()
        self.hotkey = HotkeyButton(cfg.mute_hotkey, qt_key_name)
        self.hotkey.captured.connect(self.c.set_hotkey)
        sc.add("Mute / unmute", "Works system-wide, even while KeyClick is hidden. Click to record a new "
               "combination; Backspace clears it.", self.hotkey)
        self.body.addWidget(SettingsGroup("Shortcut", "", sc))

        # startup
        st = SettingsCard()
        self.login = ToggleSwitch()
        self.login.setChecked(autostart.is_enabled())
        self.login.toggled.connect(lambda on: autostart.set_enabled(on, self.main_script))
        row = st.add("Launch at login", "Start KeyClick in the tray when you sign in, ready to play.", self.login)
        row.setEnabled(autostart.supported())
        self.body.addWidget(SettingsGroup("Startup", "", st))

        # updates
        up = SettingsCard()
        self.updates = ToggleSwitch()
        self.updates.setChecked(cfg.check_updates)
        self.updates.toggled.connect(self.c.set_check_updates)
        up.add("Tell me about new versions", "Once a day, KeyClick asks GitHub for the latest version number. "
               "Nothing you type is ever sent.", self.updates)
        self.body.addWidget(SettingsGroup("Updates", f"This is version {updates.VERSION}.", up))

        # quiet hours
        qh = SettingsCard()
        q = cfg.quiet_hours
        self.quiet = ToggleSwitch()
        self.quiet.setChecked(bool(q.get("enabled")))
        self.quiet.toggled.connect(lambda on: self._set_quiet(enabled=on))
        qh.add("Mute on a schedule", "Automatically silence sounds during the hours below, every day.",
               self.quiet)
        times = QWidget()
        th = QHBoxLayout(times)
        th.setContentsMargins(0, 0, 0, 0)
        th.setSpacing(8)
        self.q_start = self._time_edit(q.get("start", "22:00"), "start")
        self.q_end = self._time_edit(q.get("end", "07:00"), "end")
        th.addWidget(self.q_start)
        th.addWidget(label("to", "muted"))
        th.addWidget(self.q_end)
        self.quiet_row = qh.add("Hours", "", times)
        self.body.addWidget(SettingsGroup("Quiet hours", "", qh))

        # library folder
        lib = SettingsCard()
        btns = QWidget()
        bh = QHBoxLayout(btns)
        bh.setContentsMargins(0, 0, 0, 0)
        bh.setSpacing(8)
        change = QPushButton("Change…")
        change.setCursor(Qt.CursorShape.PointingHandCursor)
        change.clicked.connect(self._pick_folder)
        self.reset_dir = QPushButton("Use default", objectName="ghost")
        self.reset_dir.setCursor(Qt.CursorShape.PointingHandCursor)
        self.reset_dir.clicked.connect(lambda: self.c.set_sound_dir(""))
        bh.addWidget(self.reset_dir)
        bh.addWidget(change)
        self.folder_row = lib.add("Folder", " ", btns)
        self.folder_row.desc.setObjectName("mono")
        self.folder_row.desc.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.body.addWidget(SettingsGroup("Sound library", "Use your own recordings.", lib))

        # status
        stat = SettingsCard()
        self.kb_dot, self.kb_text = Dot(), label("", "small")
        self.kb_row = stat.add("Keyboard access", "", self._status_widget(self.kb_dot, self.kb_text))
        self.au_dot, self.au_text = Dot(), label("", "small")
        stat.add("Audio output", "", self._status_widget(self.au_dot, self.au_text))
        open_cfg = QPushButton("Open folder")
        open_cfg.setCursor(Qt.CursorShape.PointingHandCursor)
        open_cfg.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(config_path().parent))))
        cfg_row = stat.add("Settings file", str(config_path()), open_cfg)
        cfg_row.desc.setObjectName("mono")
        self.body.addWidget(SettingsGroup("Status", "", stat))

        about = label(f"KeyClick {updates.VERSION}", "small")
        about.setAlignment(Qt.AlignmentFlag.AlignCenter)
        about.setContentsMargins(0, 8, 0, 0)
        self.body.addWidget(about)
        self.body.addStretch(1)
        self.refresh()

    @staticmethod
    def _status_widget(dot: Dot, text) -> QWidget:
        w = QWidget()
        h = QHBoxLayout(w)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(8)
        h.addWidget(dot, 0, Qt.AlignmentFlag.AlignVCenter)
        h.addWidget(text)
        return w

    def _time_edit(self, hhmm: str, key: str) -> QTimeEdit:
        t = QTimeEdit(QTime.fromString(hhmm, "HH:mm"))
        t.setDisplayFormat("HH:mm")
        t.setButtonSymbols(QTimeEdit.ButtonSymbols.NoButtons)
        t.setAlignment(Qt.AlignmentFlag.AlignCenter)
        t.timeChanged.connect(lambda v: self._set_quiet(**{key: v.toString("HH:mm")}))
        return t

    def _set_quiet(self, **kw):
        self.c.set_quiet_hours(**kw)
        self.refresh()

    def _pick_folder(self):
        d = QFileDialog.getExistingDirectory(self, "Choose a folder containing wavtrim/ and wavrel/",
                                             str(self.c.sound_root))
        if d:
            self.c.set_sound_dir(d)

    def refresh(self):
        cfg = self.c.config
        self.theme.set_value(cfg.theme)
        self.hotkey.set_spec(cfg.mute_hotkey)
        self.quiet_row.setEnabled(bool(cfg.quiet_hours.get("enabled")))
        active = self.c.in_quiet_hours()
        self.quiet_row.title.setText("Hours  ·  active now" if active else "Hours")
        self.folder_row.desc.setText(str(self.c.sound_root))
        self.reset_dir.setVisible(bool(cfg.sound_dir))
        self.refresh_status()

    def refresh_status(self):
        devs = self.c.listener.device_names
        if self.c.listener.error:
            self.kb_dot.set_token("warn")
            self.kb_text.setText("Not available")
        else:
            self.kb_dot.set_token("good")
            self.kb_text.setText(f"{len(devs)} keyboard{'s' if len(devs) != 1 else ''}")
        self.kb_row.setToolTip("\n".join(devs))
        if self.c.engine.error:
            self.au_dot.set_token("danger")
            self.au_text.setText("Unavailable")
        else:
            self.au_dot.set_token("good")
            self.au_text.setText(f"Ready · {self.c.config.buffer_frames}-frame buffer")


def copy_to_clipboard(text: str) -> None:
    QApplication.clipboard().setText(text)
