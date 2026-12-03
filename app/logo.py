"""The KeyClick logo: a square keycap with an up and a pressed state.

Kept as SVG path data and rendered with QtSvg so the mark stays identical to
website/public/assets/logo.svg at any size or colour.
"""
from __future__ import annotations

from PyQt6.QtCore import QByteArray, QRectF, QSize, Qt
from PyQt6.QtGui import QIcon, QPainter, QPixmap
from PyQt6.QtSvg import QSvgRenderer

VIEWBOX = "0 0 126 98"
ASPECT = 126 / 98  # width / height of the viewBox

_BASE = "M23 10H103A20 10.7 0 0 1 123 20.7V84.5A20 10.7 0 0 1 103 95.2H23A20 10.7 0 0 1 3 84.5V20.7A20 10.7 0 0 1 23 10Z"
_RIM = "M23 11H103A19 10.17 0 0 1 122 21.16V63.04A19 10.17 0 0 1 103 73.2H23A19 10.17 0 0 1 4 63.04V21.16A19 10.17 0 0 1 23 11Z"
_CAP = "M33 2H93A15 8.03 0 0 1 108 10.03V58.13A15 8.03 0 0 1 93 66.15H33A15 8.03 0 0 1 18 58.13V10.03A15 8.03 0 0 1 33 2Z"
_TOP = "M33 3H93A14 7.49 0 0 1 107 10.49V41.66A14 7.49 0 0 1 93 49.15H33A14 7.49 0 0 1 19 41.66V10.49A14 7.49 0 0 1 33 3Z"
_DOWN = "M33.5 19.5H92.5A14 7.49 0 0 1 106.5 26.99V57.16A14 7.49 0 0 1 92.5 64.65H33.5A14 7.49 0 0 1 19.5 57.16V26.99A14 7.49 0 0 1 33.5 19.5Z"


def svg(ink: str = "#111827", fill: str = "#ffffff", pressed: bool = False) -> str:
    cap = (f'<path d="{_DOWN}" fill="{fill}" stroke="{ink}" stroke-width="4"/>' if pressed else
           f'<path d="{_CAP}" fill="{ink}"/>'
           f'<path d="{_TOP}" fill="{fill}" stroke="{ink}" stroke-width="2"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{VIEWBOX}" fill="none">'
            f'<path d="{_BASE}" fill="{ink}"/>'
            f'<path d="{_RIM}" fill="{fill}" stroke="{ink}" stroke-width="2"/>{cap}</svg>')


_cache: dict[tuple, QSvgRenderer] = {}


def paint(p: QPainter, rect: QRectF, ink: str = "#111827", fill: str = "#ffffff", pressed: bool = False) -> None:
    """Draw the logo centred in rect, keeping its aspect ratio."""
    key = (ink, fill, pressed)
    r = _cache.get(key)
    if r is None:
        r = _cache[key] = QSvgRenderer(QByteArray(svg(ink, fill, pressed).encode()))
    w = min(rect.width(), rect.height() * ASPECT)
    h = w / ASPECT
    r.render(p, QRectF(rect.center().x() - w / 2, rect.center().y() - h / 2, w, h))


def icon(muted: bool = False, size: int = 64, on_dark: bool = False) -> QIcon:
    """Square app/tray icon. Muted reads as a grey, pressed-down key; on_dark
    inverts the mark for dark panels such as the GNOME top bar."""
    pm = QPixmap(QSize(size, size))
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    if on_dark:
        ink, fill = ("#8e8e94" if muted else "#fafafa"), "#0a0a0a"
    else:
        ink, fill = ("#8e8e94" if muted else "#111827"), "#ffffff"
    paint(p, QRectF(0, 0, size, size), ink=ink, fill=fill, pressed=muted)
    p.end()
    return QIcon(pm)
