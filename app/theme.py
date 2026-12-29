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

from switches import INK, PAPER, chroma, contrast, ink_on, mix, visible_on

# Neutrals stay out of the way; colour comes from the keycap of the active switch.
# use_theme() derives the accent and the keyboard's colourway from it.
THEMES = {
    "dark": dict(
        bg="#161518", surface="#201f23", raised="#29282d", hover="#2f2e34",
        border="#323137", border_strong="#4a4951", text="#f6f5f7", muted="#b1afb8", subtle="#85838d",
        good="#4ade80", warn="#f5b84b", warn_bg="#2a2318", warn_border="#4a3b20", danger="#f87171",
    ),
    "light": dict(
        bg="#f3f3f1", surface="#ffffff", raised="#e8e8e5", hover="#e2e2de",
        border="#dcdcd8", border_strong="#bdbdb7", text="#17161a", muted="#55545b", subtle="#74737b",
        good="#16a34a", warn="#8a5300", warn_bg="#fdf4dd", warn_border="#ecd9a5", danger="#dc2626",
    ),
}


def colorway(cap: str) -> dict:
    """A keyboard in the switch's colour: pale alphas, darker modifiers, a full-colour Enter."""
    mod = mix(cap, INK, 0.42)
    alpha = mix(PAPER, cap, 0.07)
    return dict(
        cap=cap, cap_ink=ink_on(cap), kb_case=mix(cap, INK, 0.78), kb_alpha=alpha,
        kb_mod=mod, kb_mod_ink=ink_on(mod), kb_enter=cap, kb_enter_ink=ink_on(cap),
        kb_lit=visible_on(cap, alpha, 1.9),
    )


T: dict = {}


def use_theme(name: str, cap: str = "#ffc02e") -> None:
    base = THEMES[name]
    # The accent stays as vivid as the cap; its edge carries the contrast a control needs.
    # White, grey and black caps would read as "off", so those use the text colour.
    vivid = chroma(cap) >= 40 and contrast(cap, base["surface"]) >= 1.3
    accent = cap if vivid else base["text"]
    T.clear()
    T.update(base, **colorway(cap), accent=accent, on_accent=ink_on(accent),
             accent_edge=visible_on(accent, base["surface"]))


def qc(token: str, alpha: float | None = None) -> QColor:
    """Token (or a plain #rrggbb) → QColor."""
    c = QColor(T.get(token, token))
    if alpha is not None:
        c.setAlphaF(alpha)
    return c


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
    pal.setColor(QPalette.ColorRole.Highlight, qc("text"))
    pal.setColor(QPalette.ColorRole.HighlightedText, qc("bg"))
    pal.setColor(QPalette.ColorRole.ToolTipBase, qc("raised"))
    pal.setColor(QPalette.ColorRole.ToolTipText, qc("text"))
    return pal


def stylesheet() -> str:
    t = T
    return f"""
    QWidget {{ color: {t['text']}; font-size: 13px; }}
    QMainWindow, #content {{ background: {t['bg']}; }}
    #brand {{ font-size: 16px; font-weight: 700; }}

    #h2 {{ font-size: 13px; font-weight: 600; }}
    #group {{ font-size: 17px; font-weight: 700; }}
    #sub {{ color: {t['muted']}; font-size: 13px; }}
    #muted {{ color: {t['muted']}; }}
    #small {{ color: {t['muted']}; font-size: 12px; }}
    #value {{ color: {t['muted']}; font-size: 12px; }}
    #mono {{ font-family: monospace; font-size: 12px; color: {t['muted']}; }}

    #card {{ background: {t['surface']}; border: none; border-radius: 14px; }}
    #row {{ background: transparent; border-top: 1px solid {t['border']}; }}
    #row[first="true"] {{ border-top: none; }}
    #callout {{ background: {t['warn_bg']}; border: 1px solid {t['warn_border']}; border-radius: 12px; }}
    #calloutTitle {{ color: {t['warn']}; font-weight: 600; }}
    #calloutBody {{ color: {t['text']}; }}

    #update {{ background: {t['surface']}; border: 1px solid {t['border_strong']}; border-radius: 12px; }}
    #updateTitle {{ font-size: 14px; font-weight: 700; }}

    QScrollArea, #scrollInner {{ background: transparent; border: none; }}
    QScrollBar:vertical {{ width: 10px; background: transparent; margin: 2px; }}
    QScrollBar::handle:vertical {{ background: {t['border_strong']}; border-radius: 3px; min-height: 40px; }}
    QScrollBar::handle:vertical:hover {{ background: {t['subtle']}; }}
    QScrollBar:horizontal {{ height: 0; }}
    QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page {{ height: 0; width: 0; background: none; }}

    QLineEdit {{
        background: {t['surface']}; border: 1px solid {t['border']}; border-radius: 9px;
        padding: 7px 12px; selection-background-color: {t['text']}; selection-color: {t['bg']};
    }}
    QLineEdit:hover {{ border-color: {t['border_strong']}; }}
    QLineEdit:focus {{ border-color: {t['text']}; }}
    QLineEdit#search {{ padding-left: 32px; }}

    QPushButton {{
        background: {t['surface']}; border: 1px solid {t['border_strong']}; border-radius: 9px;
        padding: 7px 14px; font-weight: 600;
    }}
    QPushButton:hover {{ background: {t['raised']}; }}
    QPushButton:pressed {{ background: {t['hover']}; }}
    QPushButton:focus {{ border-color: {t['text']}; }}
    QPushButton#ghost {{ background: transparent; border-color: transparent; color: {t['muted']}; }}
    QPushButton#ghost:hover {{ background: {t['hover']}; color: {t['text']}; }}
    QPushButton#hotkey {{ min-width: 140px; border-bottom-width: 3px; }}
    QPushButton#hotkey[recording="true"] {{ border-color: {t['text']}; background: {t['raised']}; }}

    #segment {{ background: {t['raised']}; border: none; border-radius: 10px; }}
    QPushButton#segBtn {{
        background: transparent; border: 1px solid transparent; border-radius: 7px;
        padding: 5px 12px; color: {t['muted']};
    }}
    QPushButton#segBtn:hover {{ color: {t['text']}; }}
    QPushButton#segBtn:checked {{ background: {t['surface']}; color: {t['text']}; }}
    QPushButton#segBtn:focus {{ border-color: {t['subtle']}; }}

    QTimeEdit {{
        background: {t['surface']}; border: 1px solid {t['border_strong']}; border-radius: 9px;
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


def panel_stylesheet() -> str:
    """For the panels filled with the switch's colour. Kept off the app sheet so that
    choosing a switch restyles a handful of widgets instead of the whole window."""
    t = T
    return f"""
    #panelTitle {{ color: {t['cap_ink']}; font-weight: 800; }}
    #panelText {{ color: {t['cap_ink']}; font-size: 13px; }}
    QPushButton#panelPrimary {{ background: {t['cap_ink']}; border: 1px solid {t['cap_ink']}; color: {t['cap']}; padding: 8px 16px; }}
    QPushButton#panelPrimary:hover {{ background: {mix(t['cap_ink'], t['cap'], 0.14)}; }}
    QPushButton#panelPrimary:pressed {{ background: {mix(t['cap_ink'], t['cap'], 0.25)}; }}
    QPushButton#panelBtn {{ background: transparent; border: 1px solid {mix(t['cap'], t['cap_ink'], 0.45)}; color: {t['cap_ink']}; padding: 8px 14px; }}
    QPushButton#panelBtn:hover {{ background: {mix(t['cap'], t['cap_ink'], 0.1)}; }}
    QPushButton#panelPrimary:focus, QPushButton#panelBtn:focus {{ border: 2px solid {t['cap_ink']}; padding: 7px 13px; }}
    QLineEdit#tester {{
        background: transparent; border: none; border-bottom: 2px solid {mix(t['cap'], t['cap_ink'], 0.45)}; border-radius: 0;
        padding: 6px 0; font-size: 17px; font-weight: 600; color: {t['cap_ink']};
        selection-background-color: {t['cap_ink']}; selection-color: {t['cap']};
    }}
    QLineEdit#tester:focus {{ border-bottom-color: {t['cap_ink']}; }}
    """


def slider_stylesheet() -> str:
    t = T
    return f"""
    QSlider {{ min-height: 22px; }}
    QSlider::groove:horizontal {{ height: 6px; background: {t['raised']}; border: 1px solid {t['border_strong']}; border-radius: 4px; }}
    QSlider::sub-page:horizontal {{ background: {t['accent']}; border: 1px solid {t['accent_edge']}; border-radius: 4px; }}
    QSlider::handle:horizontal {{
        background: #ffffff; border: 1px solid {t['subtle']}; border-bottom-width: 3px;
        width: 14px; height: 14px; margin: -7px 0; border-radius: 5px;
    }}
    QSlider::handle:horizontal:hover, QSlider::handle:horizontal:focus {{ border-color: {t['text']}; }}
    QSlider::sub-page:horizontal:disabled {{ background: {t['border_strong']}; border-color: {t['border_strong']}; }}
    """


use_theme("light")
