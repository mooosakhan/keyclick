"""Discovers and preloads switch sounds from disk.

Layout expected under the sound root:
    wavtrim/<switch>_v<N>.wav       press variations
    wavrel/<switch>_v<N>_rel.wav    matching release sounds (optional)

Everything is decoded to float32 numpy arrays at startup so the audio thread
never touches the disk.
"""
from __future__ import annotations

import re
import wave
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

SAMPLE_RATE = 48000
_PRESS_RE = re.compile(r"^(?P<switch>.+)_v(?P<n>\d+)$")
# Listed first, in this order; every other switch follows alphabetically.
FEATURED = ("blue", "blue-low", "brown", "brown-low", "clear", "red", "tactile-strong", "thocky")


@dataclass
class SwitchSounds:
    name: str
    press: list[np.ndarray] = field(default_factory=list)
    release: list[np.ndarray] = field(default_factory=list)  # aligned with press; may be shorter


class SoundLibrary:
    def __init__(self, root: Path):
        self.root = Path(root)
        self.switches: dict[str, SwitchSounds] = {}

    @property
    def names(self) -> list[str]:
        featured = [n for n in FEATURED if n in self.switches]
        return featured + sorted(n for n in self.switches if n not in FEATURED)

    def get(self, name: str) -> SwitchSounds | None:
        return self.switches.get(name)

    def load(self) -> SoundLibrary:
        press_dir = self.root / "wavtrim"
        rel_dir = self.root / "wavrel"
        if not press_dir.is_dir():
            raise FileNotFoundError(f"No 'wavtrim' folder in {self.root}")

        grouped: dict[str, list[tuple[int, Path]]] = {}
        for p in press_dir.glob("*.wav"):
            m = _PRESS_RE.match(p.stem)
            if m:
                grouped.setdefault(m["switch"], []).append((int(m["n"]), p))

        for name, items in grouped.items():
            s = SwitchSounds(name)
            for _, p in sorted(items):
                s.press.append(trim_bleed(read_wav(p)))
                r = rel_dir / f"{p.stem}_rel.wav"
                if r.exists():
                    s.release.append(read_wav(r))
            self.switches[name] = s
        return self


def read_wav(path: Path) -> np.ndarray:
    """Decode a PCM WAV to mono float32 at SAMPLE_RATE, padded with one trailing
    zero so the engine's linear interpolation can safely read index i+1."""
    with wave.open(str(path), "rb") as w:
        ch, width, rate, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        raw = w.readframes(n)
    if width == 2:
        data = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
    elif width == 4:
        data = np.frombuffer(raw, dtype="<i4").astype(np.float32) / 2147483648.0
    elif width == 1:
        data = (np.frombuffer(raw, dtype=np.uint8).astype(np.float32) - 128.0) / 128.0
    else:
        raise ValueError(f"{path.name}: unsupported sample width {width}")
    if ch > 1:
        data = data.reshape(-1, ch).mean(axis=1)
    if rate != SAMPLE_RATE:
        t = np.arange(0, len(data), rate / SAMPLE_RATE)
        data = np.interp(t, np.arange(len(data)), data).astype(np.float32)
    return np.append(data, np.float32(0.0))


def trim_bleed(data: np.ndarray, quiet: float = 0.002, gap_s: float = 0.01, fade_s: float = 0.002) -> np.ndarray:
    """Cut a press sound at its first `gap_s` of silence after the attack.

    The trimmed press files were sliced from a sprite at fixed lengths, so most
    end with the first few ms of the *next* keystroke, which plays as a faint
    second click. Everything after the sound has decayed is dropped, with a
    short fade so the cut itself can't click. Keeps the trailing zero pad."""
    body = data[:-1]
    gap = int(gap_s * SAMPLE_RATE)
    if len(body) <= gap:
        return data
    silent = np.abs(body) < quiet
    runs = np.convolve(silent.astype(np.int32), np.ones(gap, dtype=np.int32), "valid")
    start = int(np.argmax(np.abs(body) >= quiet))  # skip any leading silence
    hits = np.nonzero(runs[start:] >= gap)[0]
    if not len(hits):
        return data
    end = start + int(hits[0])
    body = body[:end].copy()
    n = min(len(body), int(fade_s * SAMPLE_RATE))
    if n:
        body[-n:] *= np.linspace(1.0, 0.0, n, dtype=np.float32)
    return np.append(body, np.float32(0.0))
