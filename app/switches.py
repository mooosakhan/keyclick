"""What each switch looks like and how it sounds, independent of any UI toolkit.

Every switch has a keycap colour; the UI takes its accent from the active one.
Tone is measured from the samples, so custom sound folders sort correctly too.
website/scripts/switches.py exports the same data for the landing page.
"""
from __future__ import annotations

import colorsys
import zlib

import numpy as np

SAMPLE_RATE = 48000

NAMES = {
    "blue-low": "Blue Low", "blueleaf": "Blue Leaf", "boxthunder": "Box Thunder", "brown-low": "Brown Low",
    "brownbump": "Brown Bump", "bubblewrap": "Bubble Wrap", "dome45": "Dome 45", "holythock": "Holy Thock",
    "marbleclack": "Marble Clack", "model87": "Model 87", "officeblue": "Office Blue",
    "tactile-strong": "Tactile", "tealwave": "Teal Wave",
}

COLORS = {
    "arcade": "#e8453c", "beamline": "#5fd0c5", "biscuit": "#d9a566", "blue": "#2f6fed", "blue-low": "#58a6f5",
    "blueleaf": "#3a8fb7", "boulder": "#8b8d8a", "boxthunder": "#24356b", "brown": "#8a5a33",
    "brown-low": "#a97c55", "brownbump": "#6f4426", "bubble": "#f79ac0", "bubblewrap": "#bfe3f2",
    "canary": "#ffd83d", "cashmere": "#d8c3ab", "clear": "#dfe6ea", "creme": "#f3e7c9", "dome45": "#b9b4a3",
    "dynamo": "#f2701d", "ember": "#d8391f", "firefly": "#c5d92d", "glacier": "#a5d5e8", "graphite": "#4a4e54",
    "holythock": "#e9785f", "jade": "#1f9d6b", "kalimba": "#c98a2e", "kumo": "#eceff1", "marble": "#dcdad6",
    "marbleclack": "#b7bcc4", "marimba": "#b4532a", "model87": "#cfc8b2", "moss": "#6d8a3a", "nougat": "#e6c9a0",
    "obsidian": "#25222e", "officeblue": "#466a9f", "onyx": "#1f2123", "panther": "#e85d9a", "pixel": "#36c26e",
    "pond": "#2f7f79", "porcelain": "#f4f3ee", "pudding": "#f6cf65", "raindrop": "#6fa8dc", "ratchet": "#a34a3f",
    "raygun": "#ff5a4f", "red": "#dc2b2b", "silk": "#f0c9cf", "sonata": "#7a2e45", "switchblade": "#98a4ae",
    "tactile-strong": "#f39a1f", "tealwave": "#12a5a0", "telegraph": "#a08a4f", "thocky": "#ffc02e",
    "truffle": "#5a4038", "velvet": "#8e1f3c", "walnut": "#79502f",
}


def nice_name(name: str) -> str:
    return NAMES.get(name) or name.replace("-", " ").replace("_", " ").title()


def color(name: str) -> str:
    """The switch's keycap colour. Unknown switches get a stable colour from their name."""
    if name in COLORS:
        return COLORS[name]
    r, g, b = colorsys.hls_to_rgb((zlib.crc32(name.encode()) % 360) / 360, 0.55, 0.55)
    return f"#{round(r * 255):02x}{round(g * 255):02x}{round(b * 255):02x}"


# ---- colour maths ---------------------------------------------------------

INK, PAPER = "#17161a", "#ffffff"


def _rgb(h: str) -> tuple[int, int, int]:
    return int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16)


def mix(a: str, b: str, t: float) -> str:
    """a → b by t (0..1)."""
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(_rgb(a), _rgb(b), strict=True))


def _luminance(h: str) -> float:
    r, g, b = (c / 255 / 12.92 if c / 255 <= 0.04045 else ((c / 255 + 0.055) / 1.055) ** 2.4 for c in _rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: str, b: str) -> float:
    hi, lo = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def ink_on(bg: str) -> str:
    """Whichever of ink or paper reads better on bg."""
    return INK if contrast(INK, bg) >= contrast(PAPER, bg) else PAPER


def chroma(h: str) -> int:
    """How far a colour is from grey, 0..255."""
    return max(_rgb(h)) - min(_rgb(h))


def visible_on(c: str, bg: str, ratio: float = 3.0) -> str:
    """c, nudged away from bg until it stands out (a white cap still needs a visible toggle)."""
    toward = INK if _luminance(bg) > 0.4 else PAPER
    for i in range(21):
        m = mix(c, toward, i / 20)
        if contrast(m, bg) >= ratio:
            return m
    return toward


# ---- sound ----------------------------------------------------------------


def pitch_hz(takes: list[np.ndarray]) -> float:
    """Where a switch's energy sits: the energy-weighted mean of log frequency, averaged over takes."""
    out = []
    for buf in takes:
        if len(buf) < 32:
            continue
        power = np.abs(np.fft.rfft(buf)) ** 2
        freq = np.fft.rfftfreq(len(buf), 1 / SAMPLE_RATE)
        m = freq > 60
        total = power[m].sum()
        if total > 0:
            out.append(float(np.exp((power[m] * np.log(freq[m])).sum() / total)))
    return sum(out) / len(out) if out else 1000.0


def tone_word(hz: float) -> str:
    for limit, word in ((450, "Deep"), (900, "Low"), (1500, "Even"), (2300, "Crisp")):
        if hz < limit:
            return word
    return "Bright"
