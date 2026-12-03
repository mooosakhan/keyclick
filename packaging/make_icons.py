"""Render the app icons from the logo (app/logo.py) into packaging/build/.

  keyclick.ico        Windows: the logo on transparency, 16-256 px
  keyclick.iconset/   macOS: the logo on a white rounded tile, for `iconutil`
"""
import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "app"))

from PIL import Image  # noqa: E402
from PyQt6.QtCore import QRectF, Qt  # noqa: E402
from PyQt6.QtGui import QColor, QGuiApplication, QImage, QPainter, QPen  # noqa: E402

import logo  # noqa: E402

OUT = HERE / "build"


def render(size: int, tile: bool) -> QImage:
    img = QImage(size, size, QImage.Format.Format_ARGB32)
    img.fill(Qt.GlobalColor.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    if tile:
        # macOS icon grid: an ~80% rounded square, the mark inside it
        m = size * 0.1
        r = QRectF(m, m, size - 2 * m, size - 2 * m)
        p.setPen(QPen(QColor("#e4e4e1"), max(1.0, size / 512)))
        p.setBrush(QColor("#ffffff"))
        p.drawRoundedRect(r, r.width() * 0.225, r.width() * 0.225)
        inset = r.width() * 0.17
        logo.paint(p, r.adjusted(inset, inset, -inset, -inset))
    else:
        pad = size * 0.04
        logo.paint(p, QRectF(pad, pad, size - 2 * pad, size - 2 * pad))
    p.end()
    return img


def main() -> None:
    QGuiApplication(sys.argv)
    OUT.mkdir(exist_ok=True)

    # Windows .ico (Pillow writes all sizes into one file)
    big = OUT / "ico-256.png"
    render(256, tile=False).save(str(big))
    Image.open(big).save(OUT / "keyclick.ico", sizes=[(s, s) for s in (16, 24, 32, 48, 64, 128, 256)])

    # macOS .iconset (turned into keyclick.icns by `iconutil` on a Mac)
    iconset = OUT / "keyclick.iconset"
    iconset.mkdir(exist_ok=True)
    for pt in (16, 32, 128, 256, 512):
        render(pt, tile=True).save(str(iconset / f"icon_{pt}x{pt}.png"))
        render(pt * 2, tile=True).save(str(iconset / f"icon_{pt}x{pt}@2x.png"))
    print(f"icons written to {OUT}")


if __name__ == "__main__":
    main()
