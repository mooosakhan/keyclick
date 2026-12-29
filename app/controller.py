"""App core: wires key events to the audio engine and owns app state.

UI layers (PyQt now, SwiftUI later) only call the methods here and subscribe
with add_observer(); they never talk to the engine or listener directly.
Observers may be called from the key-listener thread, so UIs must marshal
to their main thread (the Qt layer does this with a signal).
"""
from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from pathlib import Path

import updates
from audio_engine import AudioEngine
from config import Config
from key_listener import KeyListener, create_listener
from sound_library import SoundLibrary

# Key centres in key-widths on a standard ANSI layout (0 = left edge of `Esc`
# column, ~15 = right edge of Backspace). Keys right of the main block pan hard right.
_ROWS = [
    (0.5, ["GRAVE", "1", "2", "3", "4", "5", "6", "7", "8", "9", "0", "MINUS", "EQUAL"]),
    (1.5, ["Q", "W", "E", "R", "T", "Y", "U", "I", "O", "P", "LEFTBRACE", "RIGHTBRACE"]),
    (1.75, ["A", "S", "D", "F", "G", "H", "J", "K", "L", "SEMICOLON", "APOSTROPHE"]),
    (2.25, ["Z", "X", "C", "V", "B", "N", "M", "COMMA", "DOT", "SLASH"]),
]
KEY_X: dict[str, float] = {k: x0 + i for x0, keys in _ROWS for i, k in enumerate(keys)}
KEY_X.update({
    "ESC": 0.5, "TAB": 0.75, "CAPSLOCK": 0.9, "LEFTSHIFT": 1.1, "LEFTCTRL": 0.6,
    "LEFTMETA": 1.9, "LEFTALT": 3.1, "SPACE": 7.5, "RIGHTALT": 11.4, "RIGHTMETA": 12.4,
    "COMPOSE": 13.1, "RIGHTCTRL": 14.3, "BACKSPACE": 14.0, "BACKSLASH": 14.25,
    "ENTER": 13.9, "RIGHTSHIFT": 13.6,
    **{f"F{i}": 1.5 + (i - 1) * 1.08 for i in range(1, 13)},
})
KEYBOARD_WIDTH = 15.0
_RIGHT_CLUSTER = ("UP", "DOWN", "LEFT", "RIGHT", "INSERT", "DELETE", "HOME", "END",
                  "PAGEUP", "PAGEDOWN", "KP", "NUMLOCK", "SYSRQ", "SCROLLLOCK", "PAUSE")

_MODIFIERS = {
    "ctrl": {"LEFTCTRL", "RIGHTCTRL"},
    "alt": {"LEFTALT", "RIGHTALT"},
    "shift": {"LEFTSHIFT", "RIGHTSHIFT"},
    "meta": {"LEFTMETA", "RIGHTMETA"},
}


def key_position(name: str) -> float:
    """-1.0 (far left) .. +1.0 (far right); 0.0 for unknown keys."""
    x = KEY_X.get(name)
    if x is None:
        return 1.0 if name.startswith(_RIGHT_CLUSTER) else 0.0
    return max(-1.0, min(1.0, (x / KEYBOARD_WIDTH) * 2.0 - 1.0))


def parse_hotkey(spec: str) -> tuple[frozenset[str], str]:
    parts = [p.strip().lower() for p in spec.split("+") if p.strip()]
    mods = frozenset(p for p in parts if p in _MODIFIERS)
    keys = [p for p in parts if p not in _MODIFIERS]
    return mods, (keys[-1].upper() if keys else "")


class Controller:
    def __init__(self, config: Config, app_dir: Path, sound_root: Path | None = None):
        self.config = config
        self.engine = AudioEngine()
        self.default_sound_root = sound_root or app_dir.parent / "sounds"
        self.library = SoundLibrary(Path(config.sound_dir) if config.sound_dir else self.default_sound_root)
        self.listener: KeyListener = create_listener(self._on_key)
        self._observers: list[Callable[[str], None]] = []
        self._key_observers: list[Callable[[str, bool], None]] = []
        self.app_dir = app_dir
        self._held: set[str] = set()
        self._hotkey = parse_hotkey(config.mute_hotkey)
        self.library_error: str | None = None

    # ---- lifecycle -------------------------------------------------------
    def start(self) -> None:
        try:
            self.library.load()
        except Exception as e:
            self.library_error = str(e)
        if self.library.names and self.config.switch not in self.library.switches:
            self.config.switch = self.library.names[0]
        self._apply_engine_settings()
        self.engine.set_sounds(self.library.get(self.config.switch))
        self.engine.start(self.config.buffer_frames)
        self.listener.start()

    def shutdown(self) -> None:
        self.listener.stop()
        self.engine.stop()
        self.config.save()

    # ---- observers -------------------------------------------------------
    def add_observer(self, fn: Callable[[str], None]) -> None:
        """fn(what) with what in {'enabled', 'switch', 'settings', 'favorites', 'library', 'theme', 'update'}."""
        self._observers.append(fn)

    def add_key_observer(self, fn: Callable[[str, bool], None]) -> None:
        """fn(name, pressed) for every real key event, audible or not (visualizers)."""
        self._key_observers.append(fn)

    def _notify(self, what: str) -> None:
        for fn in self._observers:
            fn(what)

    # ---- state mutations (called by UI) ----------------------------------
    @property
    def switch_names(self) -> list[str]:
        return self.library.names

    def set_switch(self, name: str, preview: bool = True) -> None:
        sounds = self.library.get(name)
        if not sounds:
            return
        self.config.switch = name
        self.engine.set_sounds(sounds)
        if preview:
            self.engine.preview()
        self._notify("switch")

    def set_enabled(self, on: bool) -> None:
        if on != self.config.enabled:
            self.config.enabled = on
            self._notify("enabled")

    def toggle_enabled(self) -> None:
        self.set_enabled(not self.config.enabled)

    def preview(self, name: str | None = None) -> None:
        """Audition a switch (default: the active one) without selecting it."""
        self.engine.preview(self.library.get(name) if name else None)

    def toggle_favorite(self, name: str) -> None:
        favs = self.config.favorites
        if name in favs:
            favs.remove(name)
        else:
            favs.append(name)
        self._notify("favorites")

    def set_theme(self, mode: str) -> None:
        """mode: "system", "light" or "dark"."""
        self.config.theme = mode if mode in ("system", "light", "dark") else "system"
        self._notify("theme")

    def set_hotkey(self, spec: str) -> None:
        self.config.mute_hotkey = spec
        self._hotkey = parse_hotkey(spec)
        self._notify("settings")

    def set_quiet_hours(self, **kw) -> None:
        """enabled: bool, start: 'HH:MM', end: 'HH:MM'"""
        self.config.quiet_hours = {**self.config.quiet_hours, **kw}
        self._notify("settings")

    def in_quiet_hours(self, now: datetime | None = None) -> bool:
        q = self.config.quiet_hours
        if not q.get("enabled"):
            return False
        try:
            start = _minutes(q["start"])
            end = _minutes(q["end"])
        except (KeyError, ValueError):
            return False
        now = now or datetime.now()
        m = now.hour * 60 + now.minute
        if start == end:
            return False
        return start <= m < end if start < end else (m >= start or m < end)

    @property
    def audible(self) -> bool:
        return self.config.enabled and not self.in_quiet_hours()

    @property
    def sound_root(self) -> Path:
        return self.library.root

    # ---- updates ---------------------------------------------------------
    @property
    def update_version(self) -> str:
        """The newer version there is to install, or "" when up to date or not checking."""
        c = self.config
        return c.update_latest if c.check_updates and updates.is_newer(c.update_latest) else ""

    def set_check_updates(self, on: bool) -> None:
        self.config.check_updates = on
        self._notify("update")

    def set_latest_version(self, tag: object, checked_at: float) -> None:
        """Record what GitHub answered; an answer that isn't a plain version is ignored."""
        self.config.update_checked_at = checked_at
        v = updates.parse(tag)
        if v:
            self.config.update_latest = ".".join(map(str, v))
        self._notify("update")

    def dismiss_update(self, dismissed: bool = True) -> None:
        self.config.update_dismissed = self.update_version if dismissed else ""
        self._notify("update")

    def set_sound_dir(self, path: str) -> None:
        """Load a different sound folder; keeps the old library if the new one fails."""
        lib = SoundLibrary(Path(path) if path else self.default_sound_root)
        try:
            lib.load()
        except Exception as e:
            self.library_error = str(e)
            self._notify("library")
            return
        if not lib.names:
            self.library_error = f"No switch sounds found in {lib.root / 'wavtrim'}"
            self._notify("library")
            return
        self.library, self.library_error = lib, None
        self.config.sound_dir = path
        if self.config.switch not in lib.switches:
            self.config.switch = lib.names[0]
        self.engine.set_sounds(lib.get(self.config.switch))
        self._notify("library")

    def set_volume(self, v: float) -> None:
        self.config.volume = max(0.0, min(1.0, v))
        self.engine.volume = self.config.volume
        self._notify("settings")

    def set_pan_width(self, w: float) -> None:
        self.config.pan_width = max(0.0, min(1.0, w))
        self._notify("settings")

    def update_sound_settings(self, **kw) -> None:
        """release_enabled, release_volume, randomize_variations, pitch_random_pct, buffer_frames"""
        restart = "buffer_frames" in kw and kw["buffer_frames"] != self.config.buffer_frames
        for k, v in kw.items():
            setattr(self.config, k, v)
        self._apply_engine_settings()
        if restart:
            self.engine.start(self.config.buffer_frames)
        self._notify("settings")

    def _apply_engine_settings(self) -> None:
        c, e = self.config, self.engine
        e.volume = c.volume
        e.release_enabled = c.release_enabled
        e.release_volume = c.release_volume
        e.randomize_variations = c.randomize_variations
        e.pitch_random_pct = c.pitch_random_pct

    # ---- key handling ----------------------------------------------------
    def handle_key(self, name: str, pressed: bool) -> None:
        """Entry point for any key source (system listener or in-app fallback)."""
        self._on_key(name, pressed)

    def _on_key(self, name: str, pressed: bool) -> None:
        if pressed:
            self._held.add(name)
            if self._is_hotkey(name):
                self.toggle_enabled()
                return
        else:
            self._held.discard(name)

        for fn in self._key_observers:
            fn(name, pressed)
        if not self.audible:
            return
        pan = key_position(name) * self.config.pan_width
        if pressed:
            self.engine.play_press(pan)
        else:
            self.engine.play_release(pan)

    def _is_hotkey(self, name: str) -> bool:
        mods, key = self._hotkey
        if not key or name != key:
            return False
        return all(self._held & _MODIFIERS[m] for m in mods)


def _minutes(hhmm: str) -> int:
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)
