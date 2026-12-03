"""Colour tokens and the Qt stylesheet.

`T` is the live palette: widgets that paint themselves read it at paint time,
so switching theme is just `use_theme()` followed by a repaint.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QFont, QFontDatabase, QPalette
from PyQt6.QtWidgets import QApplication

# Neutral, solid palette shared with the website: ink for primary actions,
# hairline borders, no tints or gradients. "accent" is ink, so it inverts in dark.
THEMES = {
    "dark": dict(
        bg="#0a0a0a", sidebar="#0f0f0f", surface="#121212", raised="#181818", hover="#1e1e1e",
        border="#262626", border_strong="#353535", text="#fafafa", muted="#a3a3a3", subtle="#6e6e6e",
        accent="#fafafa", accent_hover="#e2e2e2", accent_soft="#1f1f1f", on_accent="#0a0a0a",
        good="#4ade80", warn="#f5b84b", warn_bg="#1c1710", warn_border="#3a2f1c", danger="#f87171",
        key="#1c1c1c", key_edge="#2c2c2c", case="#141414", seg_on="#262626", star="#fafafa",
    ),
    "light": dict(
        bg="#ffffff", sidebar="#f7f7f6", surface="#ffffff", raised="#f7f7f6", hover="#f0f0ee",
        border="#e7e7e5", border_strong="#d4d4d1", text="#0a0a0a", muted="#5d5d63", subtle="#8e8e94",
        accent="#0a0a0a", accent_hover="#2b2b2e", accent_soft="#ececea", on_accent="#ffffff",
        good="#16a34a", warn="#a16207", warn_bg="#fefbf3", warn_border="#f1e3bf", danger="#dc2626",
        key="#ffffff", key_edge="#cfcfcb", case="#e9e9e6", seg_on="#ffffff", star="#0a0a0a",
    ),
}

T: dict = dict(THEMES["dark"])


def use_theme(name: str) -> None:
    T.clear()
    T.update(THEMES[name])


def qc(token: str, alpha: float | None = None) -> QColor:
    """Token → QColor. Accepts #rrggbbaa as well as #rrggbb."""
    v = T.get(token, token)
    if len(v) == 9:
        c = QColor(v[:7])
        c.setAlpha(int(v[7:], 16))
    else:
        c = QColor(v)
    if alpha is not None:
        c.setAlphaF(alpha)
    return c


def _rgba(hex8: str) -> str:
    if len(hex8) != 9:
        return hex8
    r, g, b, a = (int(hex8[i:i + 2], 16) for i in (1, 3, 5, 7))
    return f"rgba({r},{g},{b},{a})"


def system_prefers_dark(app: QApplication) -> bool:
    if sys.platform.startswith("linux"):
        try:
            out = subprocess.run(
                ["gsettings", "get", "org.gnome.desktop.interface", "color-scheme"],
                capture_output=True, text=True, timeout=1,
            ).stdout
            if out:
                return "dark" in out
        except (OSError, subprocess.SubprocessError):
            pass
    hints = app.styleHints()
    if hasattr(hints, "colorScheme"):  # Qt 6.5+; Ubuntu 24.04 ships Qt 6.4
        return hints.colorScheme() == Qt.ColorScheme.Dark
    return app.palette().window().color().lightness() < 128


FONT_DIR = Path(__file__).resolve().parent / "fonts"


def pick_font() -> QFont:
    # Bundled fonts (e.g. Geist .ttf/.otf dropped into ./fonts) win over system ones.
    if FONT_DIR.is_dir():
        for f in sorted(FONT_DIR.iterdir()):
            if f.suffix.lower() in (".ttf", ".otf"):
                QFontDatabase.addApplicationFont(str(f))
    families = set(QFontDatabase.families())
    for name in ("Geist", "Inter", "Inter Variable", "Ubuntu Sans", "Cantarell", "Noto Sans", "Segoe UI", "SF Pro Text"):
        if name in families:
            f = QFont(name)
            break
    else:
        f = QFont()
    f.setPixelSize(13)
    f.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
    return f


def palette() -> QPalette:
    pal = QPalette()
    pal.setColor(QPalette.ColorRole.Window, qc("bg"))
    pal.setColor(QPalette.ColorRole.Base, qc("surface"))
    pal.setColor(QPalette.ColorRole.AlternateBase, qc("raised"))
    pal.setColor(QPalette.ColorRole.Text, qc("text"))
    pal.setColor(QPalette.ColorRole.WindowText, qc("text"))
    pal.setColor(QPalette.ColorRole.ButtonText, qc("text"))
    pal.setColor(QPalette.ColorRole.Button, qc("raised"))
    pal.setColor(QPalette.ColorRole.PlaceholderText, qc("subtle"))
    pal.setColor(QPalette.ColorRole.Highlight, qc("accent"))
    pal.setColor(QPalette.ColorRole.HighlightedText, qc("on_accent"))
    pal.setColor(QPalette.ColorRole.ToolTipBase, qc("raised"))
    pal.setColor(QPalette.ColorRole.ToolTipText, qc("text"))
    return pal


def stylesheet() -> str:
    t = {k: _rgba(v) for k, v in T.items()}
    return f"""
    QWidget {{ color: {t['text']}; font-size: 13px; }}
    QMainWindow, #content {{ background: {t['bg']}; }}
    #sidebar {{ background: {t['sidebar']}; border-right: 1px solid {t['border']}; }}
    #brand {{ font-size: 14px; font-weight: 600; }}
    #brandSub {{ color: {t['subtle']}; font-size: 11px; }}
    #navLabel {{ color: {t['subtle']}; font-size: 11px; font-weight: 600; padding-left: 10px; }}

    #h1 {{ font-size: 24px; font-weight: 600; }}
    #sub {{ color: {t['muted']}; font-size: 13px; }}
    #h2 {{ font-size: 14px; font-weight: 600; }}
    #eyebrow {{ color: {t['muted']}; font-size: 12px; font-weight: 500; }}
    #muted {{ color: {t['muted']}; }}
    #small {{ color: {t['muted']}; font-size: 12px; }}
    #big {{ font-size: 28px; font-weight: 600; }}
    #value {{ color: {t['muted']}; font-size: 12px; }}
    #mono {{ font-family: monospace; font-size: 12px; color: {t['muted']}; }}

    #card {{ background: {t['surface']}; border: 1px solid {t['border']}; border-radius: 12px; }}
    #row {{ background: transparent; border-top: 1px solid {t['border']}; }}
    #row[first="true"] {{ border-top: none; }}
    #callout {{ background: {t['warn_bg']}; border: 1px solid {t['warn_border']}; border-radius: 10px; }}
    #calloutTitle {{ color: {t['warn']}; font-weight: 600; }}
    #calloutBody {{ color: {t['text']}; }}

    QScrollArea, #scrollInner {{ background: transparent; border: none; }}
    QScrollBar:vertical {{ width: 10px; background: transparent; margin: 2px; }}
    QScrollBar::handle:vertical {{ background: {t['border_strong']}; border-radius: 3px; min-height: 40px; }}
    QScrollBar::handle:vertical:hover {{ background: {t['subtle']}; }}
    QScrollBar:horizontal {{ height: 0; }}
    QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page {{ height: 0; width: 0; background: none; }}

    QLineEdit {{
        background: {t['surface']}; border: 1px solid {t['border']}; border-radius: 8px;
        padding: 8px 12px; selection-background-color: {t['accent']}; selection-color: {t['on_accent']};
    }}
    QLineEdit:hover {{ border-color: {t['border_strong']}; }}
    QLineEdit:focus {{ border-color: {t['text']}; }}
    QLineEdit#search {{ padding-left: 32px; }}
    QLineEdit#tester {{ padding: 10px 14px; font-size: 14px; }}

    QPushButton {{
        background: {t['surface']}; border: 1px solid {t['border_strong']}; border-radius: 8px;
        padding: 7px 14px; font-weight: 500;
    }}
    QPushButton:hover {{ background: {t['raised']}; }}
    QPushButton:pressed {{ background: {t['hover']}; }}
    QPushButton:focus {{ border-color: {t['text']}; }}
    QPushButton#primary {{ background: {t['accent']}; border-color: {t['accent']}; color: {t['on_accent']}; }}
    QPushButton#primary:hover {{ background: {t['accent_hover']}; border-color: {t['accent_hover']}; }}
    QPushButton#ghost {{ background: transparent; border-color: transparent; color: {t['muted']}; }}
    QPushButton#ghost:hover {{ background: {t['hover']}; color: {t['text']}; }}
    QPushButton#hotkey {{ font-family: monospace; min-width: 140px; border-bottom-width: 2px; }}
    QPushButton#hotkey[recording="true"] {{ border-color: {t['text']}; background: {t['accent_soft']}; }}

    #segment {{ background: {t['raised']}; border: 1px solid {t['border']}; border-radius: 8px; }}
    QPushButton#segBtn {{
        background: transparent; border: 1px solid transparent; border-radius: 6px;
        padding: 5px 12px; color: {t['muted']}; font-weight: 500;
    }}
    QPushButton#segBtn:hover {{ color: {t['text']}; }}
    QPushButton#segBtn:checked {{ background: {t['seg_on']}; color: {t['text']}; border-color: {t['border_strong']}; }}

    QSlider {{ min-height: 22px; }}
    QSlider::groove:horizontal {{ height: 2px; background: {t['border_strong']}; border-radius: 1px; }}
    QSlider::sub-page:horizontal {{ background: {t['accent']}; border-radius: 1px; }}
    QSlider::handle:horizontal {{
        background: #ffffff; border: 1px solid {t['border_strong']};
        width: 14px; height: 14px; margin: -7px 0; border-radius: 8px;
    }}
    QSlider::handle:horizontal:hover {{ border-color: {t['text']}; }}
    QSlider::sub-page:horizontal:disabled {{ background: {t['subtle']}; }}

    QTimeEdit {{
        background: {t['surface']}; border: 1px solid {t['border']}; border-radius: 8px;
        padding: 6px 10px; min-width: 70px;
    }}
    QTimeEdit:focus {{ border-color: {t['text']}; }}
    QTimeEdit:disabled {{ color: {t['subtle']}; }}
    QTimeEdit::up-button, QTimeEdit::down-button {{ width: 0; border: none; }}

    QToolTip {{ background: {t['raised']}; color: {t['text']}; border: 1px solid {t['border_strong']}; padding: 5px 8px; border-radius: 6px; }}
    QMenu {{ background: {t['surface']}; border: 1px solid {t['border']}; padding: 5px; border-radius: 10px; }}
    QMenu::item {{ padding: 7px 26px 7px 12px; border-radius: 6px; }}
    QMenu::item:selected {{ background: {t['hover']}; color: {t['text']}; }}
    QMenu::item:disabled {{ color: {t['subtle']}; }}
    QMenu::separator {{ height: 1px; background: {t['border']}; margin: 5px 6px; }}
    QMenu::indicator {{ width: 14px; height: 14px; left: 6px; }}
    """
