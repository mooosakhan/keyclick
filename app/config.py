"""Persistent settings.

A plain dataclass serialized to JSON. On macOS this maps 1:1 onto a Codable
struct stored in UserDefaults; nothing here imports Qt or Linux-only modules.
"""
from __future__ import annotations

import json
import os
import sys
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path


def config_path() -> Path:
    if sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    elif sys.platform == "win32":
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    return base / "keyclick" / "config.json"


@dataclass
class Config:
    # Main window
    switch: str = "thocky"
    theme: str = "system"          # "system", "light" or "dark"
    favorites: list = field(default_factory=list)
    library_sort: str = "tone"     # "tone" (deep to bright) or "name"
    enabled: bool = True
    volume: float = 0.8          # 0..1 master gain
    pan_width: float = 0.6       # 0 = mono, 1 = full stereo spread across the keyboard

    # Sound (engine) — exposed in the Settings window in phase 2
    release_enabled: bool = True
    release_volume: float = 0.6
    randomize_variations: bool = True
    pitch_random_pct: float = 2.0   # +/- percent playback-rate jitter per keystroke
    buffer_frames: int = 256

    # System
    mute_hotkey: str = "ctrl+alt+k"
    sound_dir: str = ""             # empty = folder that contains this app
    start_hidden: bool = False      # unused; kept so older config files load
    login_default_applied: bool = False  # launch-at-login is turned on once, on first run

    # Updates: a daily look at GitHub's latest release (see updates.py)
    check_updates: bool = True
    update_checked_at: float = 0.0  # Unix time of the last answer
    update_latest: str = ""         # newest version seen, e.g. "1.2.0"
    update_dismissed: str = ""      # version whose notice was closed with Later
    update_notified: str = ""       # version already announced from the tray

    # Quiet hours mute sounds between start and end (local time, may cross midnight)
    app_rules: list = field(default_factory=list)  # reserved for per-app rules
    quiet_hours: dict = field(default_factory=lambda: {"enabled": False, "start": "22:00", "end": "07:00"})

    @classmethod
    def load(cls, path: Path | None = None) -> Config:
        path = path or config_path()
        try:
            raw = json.loads(path.read_text())
        except (OSError, ValueError):
            return cls()
        known = {f.name for f in fields(cls)}
        cfg = cls(**{k: v for k, v in raw.items() if k in known})
        cfg.volume = _clamp(cfg.volume, 0.0, 1.0)
        cfg.pan_width = _clamp(cfg.pan_width, 0.0, 1.0)
        cfg.release_volume = _clamp(cfg.release_volume, 0.0, 1.0)
        cfg.pitch_random_pct = _clamp(cfg.pitch_random_pct, 0.0, 20.0)
        cfg.buffer_frames = int(_clamp(cfg.buffer_frames, 64, 2048))
        cfg.update_checked_at = _clamp(cfg.update_checked_at, 0.0, float("inf"))
        return cfg

    def save(self, path: Path | None = None) -> None:
        path = path or config_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(asdict(self), indent=2))
        tmp.replace(path)  # atomic: never leaves a half-written config


def _clamp(v, lo, hi):
    try:
        return max(lo, min(hi, float(v)))
    except (TypeError, ValueError):
        return lo
