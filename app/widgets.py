"""Custom-painted widgets. Colours always come from theme.T at paint time."""
from __future__ import annotations

import math
import time

from PyQt6.QtCore import (
    QEasingCurve,
    QPointF,
    QRectF,
    QSize,
    Qt,
    QTimer,
    QVariantAnimation,
    pyqtSignal,
)
from PyQt6.QtGui import (
    QColor,
    QFont,
    QIcon,
    QKeyEvent,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QPolygonF,
)
from PyQt6.QtWidgets import (
    QAbstractButton,
    QButtonGroup,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSizePolicy,
    QSlider,
    QVBoxLayout,
    QWidget,
)

import logo
from theme import T, qc


def kbd_focus(w: QWidget) -> bool:
    """Focus ring only for keyboard navigation, not after a mouse click."""
    return w.hasFocus() and getattr(w, "_kbd", False)


class _KbdFocusButton(QAbstractButton):
    """Button base that remembers whether focus arrived by keyboard (a plain
    mixin here segfaults on PyQt 6.4, which Ubuntu 24.04 ships)."""

    def focusInEvent(self, e):
        self._kbd = e.reason() in (Qt.FocusReason.TabFocusReason, Qt.FocusReason.BacktabFocusReason)
        super().focusInEvent(e)
        self.update()

    def focusOutEvent(self, e):
        self._kbd = False
        super().focusOutEvent(e)
        self.update()

# ---------------------------------------------------------------- icons ----


def draw_icon(p: QPainter, name: str, r: QRectF, color: QColor) -> None:
    """Small line icons on a 16-unit grid, scaled into r."""
    p.save()
    p.translate(r.topLeft())
    s = min(r.width(), r.height()) / 16.0
    p.scale(s, s)
    pen = QPen(color, 1.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)
    if name == "library":
        for x, y in ((2, 2), (9, 2), (2, 9), (9, 9)):
            p.drawRoundedRect(QRectF(x, y, 5, 5), 1.5, 1.5)
    elif name == "sound":
        for x, h in ((3, 6), (6.3, 10), (9.7, 4), (13, 8)):
            p.drawLine(QPointF(x, 8 - h / 2), QPointF(x, 8 + h / 2))
    elif name == "general":
        p.drawLine(QPointF(2, 5), QPointF(14, 5))
        p.drawLine(QPointF(2, 11), QPointF(14, 11))
        p.setBrush(qc("sidebar"))
        p.drawEllipse(QPointF(10.5, 5), 2, 2)
        p.drawEllipse(QPointF(5.5, 11), 2, 2)
    elif name == "search":
        p.drawEllipse(QPointF(7, 7), 4.5, 4.5)
        p.drawLine(QPointF(10.4, 10.4), QPointF(14, 14))
    elif name == "play":
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(color)
        p.drawPolygon(QPolygonF([QPointF(5, 3.2), QPointF(13, 8), QPointF(5, 12.8)]))
    elif name in ("star", "star_on"):
        pts = []
        for i in range(10):
            a = -math.pi / 2 + i * math.pi / 5
            rad = 6.6 if i % 2 == 0 else 2.9
            pts.append(QPointF(8 + rad * math.cos(a), 8.6 + rad * math.sin(a)))
        if name == "star_on":
            p.setBrush(color)
        p.drawPolygon(QPolygonF(pts))
    elif name == "speaker":
        path = QPainterPath()
        path.moveTo(2, 6)
        path.lineTo(5, 6)
        path.lineTo(8.5, 3)
        path.lineTo(8.5, 13)
        path.lineTo(5, 10)
        path.lineTo(2, 10)
        path.closeSubpath()
        p.drawPath(path)
        p.drawArc(QRectF(8, 5, 4, 6), -60 * 16, 120 * 16)
        p.drawArc(QRectF(8, 2.5, 7, 11), -60 * 16, 120 * 16)
    elif name == "warn":
        path = QPainterPath()
        path.moveTo(8, 2)
        path.lineTo(14.5, 13.5)
        path.lineTo(1.5, 13.5)
        path.closeSubpath()
        p.drawPath(path)
        p.drawLine(QPointF(8, 6.5), QPointF(8, 9.5))
        p.drawPoint(QPointF(8, 11.6))
    elif name == "power":
        p.drawArc(QRectF(2.5, 3, 11, 11), 120 * 16, -240 * 16)
        p.drawLine(QPointF(8, 1.8), QPointF(8, 7.5))
    elif name == "folder":
        path = QPainterPath()
        path.moveTo(2, 4)
        path.lineTo(6, 4)
        path.lineTo(7.5, 5.5)
        path.lineTo(14, 5.5)
        path.lineTo(14, 13)
        path.lineTo(2, 13)
        path.closeSubpath()
        p.drawPath(path)
    p.restore()


def icon(name: str, token: str = "muted", size: int = 16) -> QIcon:
    dpr = 2
    pm = QPixmap(size * dpr, size * dpr)
    pm.setDevicePixelRatio(dpr)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    draw_icon(p, name, QRectF(0, 0, size, size), qc(token))
    p.end()
    return QIcon(pm)


def app_icon(muted: bool = False, size: int = 64) -> QIcon:
    return logo.icon(muted, size)


def hotkey_label(spec: str) -> str:
    names = {"ctrl": "Ctrl", "alt": "Alt", "shift": "Shift", "meta": "Super"}
    parts = [p for p in spec.split("+") if p]
    return " + ".join(names.get(p, p.upper() if len(p) <= 2 else p.capitalize()) for p in parts) or "None"


# ------------------------------------------------------------- controls ----


class ToggleSwitch(_KbdFocusButton):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self._pos = 0.0
        self._anim = QVariantAnimation(self, duration=140, easingCurve=QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._tick)
        self.toggled.connect(self._animate)

    def sizeHint(self) -> QSize:
        return QSize(40, 22)

    def _tick(self, v):
        self._pos = float(v)
        self.update()

    def _animate(self, on: bool):
        self._anim.stop()
        self._anim.setStartValue(self._pos)
        self._anim.setEndValue(1.0 if on else 0.0)
        self._anim.start()

    def setChecked(self, on: bool):  # noqa: N802 — instant when set programmatically
        super().setChecked(on)
        self._anim.stop()
        self._pos = 1.0 if on else 0.0
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        off, on = qc("border_strong"), qc("accent")
        if not self.isEnabled():
            on = qc("subtle")
        t = self._pos
        track = QColor(
            int(off.red() + (on.red() - off.red()) * t),
            int(off.green() + (on.green() - off.green()) * t),
            int(off.blue() + (on.blue() - off.blue()) * t),
        )
        if kbd_focus(self):
            p.setPen(QPen(qc("subtle"), 2))
        else:
            p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(track)
        p.drawRoundedRect(r, r.height() / 2, r.height() / 2)
        d = r.height() - 6
        x = r.left() + 3 + (r.width() - d - 6) * t
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(qc("on_accent") if t > 0.5 else QColor("#ffffff"))
        p.drawEllipse(QRectF(x, r.top() + 3, d, d))


class LogoButton(QAbstractButton):
    """The logo as a real keycap: it sinks while pressed or while any key is held."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(36, 28)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setToolTip("Press me")
        self.held = 0
        self.muted = False
        self.pressed.connect(self.update)
        self.released.connect(self.update)

    def key_event(self, pressed: bool):
        self.held = max(0, self.held + (1 if pressed else -1))
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        down = self.isDown() or self.held > 0
        ink = T["subtle"] if self.muted else T["text"]
        logo.paint(p, QRectF(self.rect()), ink=ink, fill=T["bg"], pressed=down)


class NavButton(_KbdFocusButton):
    def __init__(self, text: str, icon_name: str, shortcut: str = "", parent=None):
        super().__init__(parent)
        self.setText(text)
        self.icon_name = icon_name
        self.shortcut_hint = shortcut
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setFixedHeight(34)

    def enterEvent(self, e):
        self.update()

    def leaveEvent(self, e):
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect())
        on = self.isChecked()
        if on:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(qc("accent_soft"))
            p.drawRoundedRect(r, 8, 8)
        elif self.underMouse():
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(qc("hover"))
            p.drawRoundedRect(r, 8, 8)
        if kbd_focus(self):
            p.setPen(QPen(qc("text"), 1.5))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(r.adjusted(1, 1, -1, -1), 7, 7)
        draw_icon(p, self.icon_name, QRectF(12, (r.height() - 16) / 2, 16, 16), qc("text" if on else "muted"))
        f = QFont(self.font())
        f.setWeight(QFont.Weight.DemiBold if on else QFont.Weight.Medium)
        p.setFont(f)
        p.setPen(qc("text" if on else "muted"))
        p.drawText(r.adjusted(38, 0, -10, 0), Qt.AlignmentFlag.AlignVCenter, self.text())
        if self.shortcut_hint and (self.underMouse() or on):
            f.setPixelSize(11)
            f.setWeight(QFont.Weight.Normal)
            p.setFont(f)
            p.setPen(qc("subtle"))
            p.drawText(r.adjusted(0, 0, -10, 0), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight,
                       self.shortcut_hint)


class Segmented(QFrame):
    """Pill segmented control. Emits the value of the chosen option."""
    changed = pyqtSignal(object)

    def __init__(self, options: list[tuple[str, object]], parent=None):
        super().__init__(parent, objectName="segment")
        row = QHBoxLayout(self)
        row.setContentsMargins(3, 3, 3, 3)
        row.setSpacing(2)
        self.group = QButtonGroup(self, exclusive=True)
        self.buttons: dict[object, QPushButton] = {}
        for label, value in options:
            b = QPushButton(label, objectName="segBtn", checkable=True)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda _=False, v=value: self.changed.emit(v))
            self.group.addButton(b)
            self.buttons[value] = b
            row.addWidget(b)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

    def set_value(self, value) -> None:
        b = self.buttons.get(value)
        if b:
            b.setChecked(True)

    def set_label(self, value, text: str) -> None:
        if value in self.buttons:
            self.buttons[value].setText(text)


class SearchField(QLineEdit):
    def __init__(self, placeholder: str, parent=None):
        super().__init__(parent, objectName="search", placeholderText=placeholder)
        self.setClearButtonEnabled(True)

    def keyPressEvent(self, e: QKeyEvent):
        if e.key() == Qt.Key.Key_Escape and self.text():
            self.clear()
            return
        super().keyPressEvent(e)

    def paintEvent(self, e):
        super().paintEvent(e)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        draw_icon(p, "search", QRectF(11, (self.height() - 14) / 2, 14, 14),
                  qc("text" if self.hasFocus() else "subtle"))


class HotkeyButton(QPushButton):
    """Click, then press a combination. Esc cancels, Backspace clears."""
    captured = pyqtSignal(str)
    _MODS = ((Qt.KeyboardModifier.ControlModifier, "ctrl"), (Qt.KeyboardModifier.AltModifier, "alt"),
             (Qt.KeyboardModifier.ShiftModifier, "shift"), (Qt.KeyboardModifier.MetaModifier, "meta"))
    _MOD_KEYS = {Qt.Key.Key_Control, Qt.Key.Key_Alt, Qt.Key.Key_Shift, Qt.Key.Key_Meta, Qt.Key.Key_AltGr,
                 Qt.Key.Key_Super_L, Qt.Key.Key_Super_R}

    def __init__(self, spec: str, key_name, parent=None):
        super().__init__(parent, objectName="hotkey")
        self.spec = spec
        self.key_name = key_name  # QKeyEvent -> platform key name ("" if unsupported)
        self.recording = False
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.clicked.connect(self._start)
        self._render()

    def set_spec(self, spec: str) -> None:
        self.spec = spec
        self._render()

    def _render(self):
        self.setProperty("recording", self.recording)
        self.setText("Press keys…" if self.recording else hotkey_label(self.spec))
        self.style().unpolish(self)
        self.style().polish(self)

    def _start(self):
        self.recording = True
        self.grabKeyboard()
        self._render()

    def _stop(self):
        self.recording = False
        self.releaseKeyboard()
        self._render()

    def focusOutEvent(self, e):
        if self.recording:
            self._stop()
        super().focusOutEvent(e)

    def keyPressEvent(self, e: QKeyEvent):
        if not self.recording:
            return super().keyPressEvent(e)
        k = e.key()
        if k == Qt.Key.Key_Escape:
            return self._stop()
        if k in self._MOD_KEYS:
            mods = [n for m, n in self._MODS if e.modifiers() & m]
            self.setText(" + ".join(hotkey_label(m) for m in mods) + " + …")
            return
        name = self.key_name(e)
        mods = [n for m, n in self._MODS if e.modifiers() & m]
        if k == Qt.Key.Key_Backspace and not mods:
            self.spec = ""
        elif not name or not mods:
            self.setText("Add Ctrl, Alt or Super")
            return
        else:
            self.spec = "+".join(mods + [name.lower()])
        self._stop()
        self.captured.emit(self.spec)


class Dot(QWidget):
    def __init__(self, token: str = "good", parent=None):
        super().__init__(parent)
        self.token = token
        self.setFixedSize(10, 10)

    def set_token(self, token: str):
        self.token = token
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(qc(self.token))
        p.drawEllipse(QRectF(1.5, 1.5, 7, 7))


class IconLabel(QWidget):
    def __init__(self, name: str, token: str = "muted", size: int = 16, parent=None):
        super().__init__(parent)
        self.name, self.token = name, token
        self.setFixedSize(size, size)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        draw_icon(p, self.name, QRectF(self.rect()), qc(self.token))


# --------------------------------------------------------------- layout ----


def label(text: str = "", name: str = "", wrap: bool = False) -> QLabel:
    lb = QLabel(text, objectName=name)
    lb.setWordWrap(wrap)
    return lb


class SettingsCard(QFrame):
    """A card of rows: title + description on the left, a control on the right."""

    def __init__(self, parent=None):
        super().__init__(parent, objectName="card")
        self.col = QVBoxLayout(self)
        self.col.setContentsMargins(0, 0, 0, 0)
        self.col.setSpacing(0)

    def add(self, title: str, desc: str, control: QWidget | None = None, stretch_control=False) -> QWidget:
        row = QWidget(objectName="row")
        row.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        row.setProperty("first", self.col.count() == 0)
        h = QHBoxLayout(row)
        h.setContentsMargins(18, 14, 18, 14)
        h.setSpacing(24)
        text = QVBoxLayout()
        text.setSpacing(3)
        row.title = label(title, "h2")
        text.addWidget(row.title)
        row.desc = label(desc, "small", wrap=True)
        row.desc.setVisible(bool(desc))
        text.addWidget(row.desc)
        h.addLayout(text, 1)
        if control is not None:
            h.addWidget(control, 1 if stretch_control else 0, Qt.AlignmentFlag.AlignVCenter)
        self.col.addWidget(row)
        return row


class SliderControl(QWidget):
    """Slider + right-aligned value readout. Values are ints; fmt formats them."""
    valueChanged = pyqtSignal(int)

    def __init__(self, lo: int, hi: int, value: int, fmt=lambda v: f"{v}%", width: int = 220, parent=None):
        super().__init__(parent)
        h = QHBoxLayout(self)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(12)
        self.slider = QSlider(Qt.Orientation.Horizontal, minimum=lo, maximum=hi)
        self.slider.setValue(value)
        self.slider.setFixedWidth(width)
        self.slider.setCursor(Qt.CursorShape.PointingHandCursor)
        self.fmt = fmt
        self.readout = label(fmt(value), "value")
        self.readout.setFixedWidth(44)
        self.readout.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.slider.valueChanged.connect(self._changed)
        h.addWidget(self.slider)
        h.addWidget(self.readout)

    def _changed(self, v):
        self.readout.setText(self.fmt(v))
        self.valueChanged.emit(v)

    def set_value(self, v: int):
        self.slider.blockSignals(True)
        self.slider.setValue(v)
        self.slider.blockSignals(False)
        self.readout.setText(self.fmt(v))


class Callout(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent, objectName="callout")
        h = QHBoxLayout(self)
        h.setContentsMargins(14, 12, 14, 12)
        h.setSpacing(12)
        h.addWidget(IconLabel("warn", "warn", 18), 0, Qt.AlignmentFlag.AlignTop)
        text = QVBoxLayout()
        text.setSpacing(4)
        self.title = label("", "calloutTitle")
        self.body = label("", "calloutBody", wrap=True)
        self.body.setTextFormat(Qt.TextFormat.RichText)
        self.body.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        text.addWidget(self.title)
        text.addWidget(self.body)
        h.addLayout(text, 1)
        self.actions = QHBoxLayout()
        self.actions.setSpacing(8)
        h.addLayout(self.actions)


# --------------------------------------------------------- switch cards ----


class SwitchCard(_KbdFocusButton):
    favorite_clicked = pyqtSignal(str)
    preview_clicked = pyqtSignal(str)

    H = 108

    def __init__(self, name: str, peaks: list[float], variations: int, has_release: bool, parent=None):
        super().__init__(parent)
        self.name = name
        self.peaks = peaks
        self.meta = f"{variations} variation{'s' if variations != 1 else ''}" + (" · release" if has_release else "")
        self.active = False
        self.favorite = False
        self.setCheckable(False)
        self.setFixedHeight(self.H)
        self.setMinimumWidth(170)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setMouseTracking(True)
        self.setToolTip("")
        self._flash = 0.0
        self._flash_timer = QTimer(self, interval=16, timeout=self._fade)

    # geometry of hot zones
    def _star_rect(self) -> QRectF:
        return QRectF(self.width() - 36, 10, 26, 26)

    def _play_rect(self) -> QRectF:
        return QRectF(self.width() - 42, self.H - 42, 30, 30)

    def flash(self):
        self._flash = 1.0
        self._flash_timer.start()

    def _fade(self):
        self._flash = max(0.0, self._flash - 0.06)
        if self._flash == 0.0:
            self._flash_timer.stop()
        self.update()

    def enterEvent(self, e):
        self.update()

    def leaveEvent(self, e):
        self.update()

    def mouseMoveEvent(self, e):
        self.update()
        super().mouseMoveEvent(e)

    def mousePressEvent(self, e):
        pos = e.position()
        if e.button() == Qt.MouseButton.LeftButton:
            if self._star_rect().contains(pos):
                self.favorite_clicked.emit(self.name)
                return
            if self._play_rect().contains(pos):
                self.flash()
                self.preview_clicked.emit(self.name)
                return
        super().mousePressEvent(e)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        hover = self.underMouse()
        mouse = self.mapFromGlobal(self.cursor().pos()).toPointF() if hover else QPointF(-1, -1)

        # card
        p.setBrush(qc("surface"))
        if self.active:
            p.setPen(QPen(qc("text"), 1.5))
        elif hover or kbd_focus(self):
            p.setPen(QPen(qc("border_strong"), 1))
        else:
            p.setPen(QPen(qc("border"), 1))
        p.drawRoundedRect(r, 10, 10)
        if kbd_focus(self):
            p.setPen(QPen(qc("subtle"), 2))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(r.adjusted(1.5, 1.5, -1.5, -1.5), 9, 9)

        # title + meta
        f = QFont(self.font())
        f.setPixelSize(14)
        f.setWeight(QFont.Weight.DemiBold)
        p.setFont(f)
        p.setPen(qc("text"))
        title = p.fontMetrics().elidedText(self.name.capitalize(), Qt.TextElideMode.ElideRight, int(r.width() - 60))
        p.drawText(QRectF(16, 14, r.width() - 56, 20), Qt.AlignmentFlag.AlignVCenter, title)
        f.setPixelSize(11)
        f.setWeight(QFont.Weight.Normal)
        p.setFont(f)
        p.setPen(qc("subtle"))
        p.drawText(QRectF(16, 34, r.width() - 56, 16), Qt.AlignmentFlag.AlignVCenter, self.meta)

        # favourite star
        if self.favorite or hover:
            sr = self._star_rect()
            if hover and sr.contains(mouse):
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(qc("hover"))
                p.drawRoundedRect(sr, 6, 6)
            draw_icon(p, "star_on" if self.favorite else "star", sr.adjusted(5, 5, -5, -5),
                      qc("star" if self.favorite else "subtle"))

        # waveform
        play_r = self._play_rect()
        wave = QRectF(16, self.H - 40, r.width() - 32 - (play_r.width() + 8 if hover else 0), 26)
        n = len(self.peaks)
        if n:
            step = wave.width() / n
            bw = max(1.5, step * 0.55)
            col = qc("text") if self.active or self._flash else qc("muted" if hover else "subtle")
            p.setPen(Qt.PenStyle.NoPen)
            for i, v in enumerate(self.peaks):
                amp = v * (1.0 + 0.25 * self._flash)
                h = max(2.0, min(wave.height(), amp * wave.height()))
                x = wave.left() + i * step
                c = QColor(col)
                c.setAlphaF(0.55 + 0.45 * v)
                p.setBrush(c)
                p.drawRoundedRect(QRectF(x, wave.center().y() - h / 2, bw, h), bw / 2, bw / 2)

        # audition button
        if hover:
            over = play_r.contains(mouse)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(qc("accent") if over else qc("surface"))
            p.drawEllipse(play_r)
            if not over:
                p.setPen(QPen(qc("border_strong"), 1))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawEllipse(play_r.adjusted(0.5, 0.5, -0.5, -0.5))
            draw_icon(p, "play", play_r.adjusted(8, 8, -8, -8), qc("on_accent" if over else "text"))

        # active badge
        if self.active and not hover:
            f.setPixelSize(10)
            f.setWeight(QFont.Weight.Bold)
            p.setFont(f)
            text = "Active"
            tw = p.fontMetrics().horizontalAdvance(text) + 14
            badge = QRectF(r.right() - tw - 12 - (24 if self.favorite else 0), 14, tw, 18)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(qc("accent"))
            p.drawRoundedRect(badge, 5, 5)
            p.setPen(qc("on_accent"))
            p.drawText(badge, Qt.AlignmentFlag.AlignCenter, text)


class CardGrid(QWidget):
    """Responsive grid: as many columns as fit at the cards' minimum width."""

    def __init__(self, min_card_w: int = 190, spacing: int = 12, parent=None):
        super().__init__(parent, objectName="scrollInner")
        self.min_w = min_card_w
        self.grid = QGridLayout(self)
        self.grid.setContentsMargins(0, 0, 0, 24)
        self.grid.setSpacing(spacing)
        self.grid.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.cards: list[QWidget] = []
        self.visible_cards: list[QWidget] = []
        self._cols = 0

    def set_cards(self, cards: list[QWidget]):
        for c in self.cards:
            c.setParent(None)
            c.deleteLater()
        self.cards = cards
        for c in cards:
            c.setParent(self)
        self.show_only(cards)

    def show_only(self, cards: list[QWidget]):
        self.visible_cards = cards
        self._cols = 0
        self._relayout()

    def _columns(self) -> int:
        sp = self.grid.spacing()
        return max(1, (self.width() + sp) // (self.min_w + sp))

    def _relayout(self):
        cols = self._columns()
        if cols == self._cols:
            return
        self._cols = cols
        while self.grid.count():
            self.grid.takeAt(0)
        shown = set(map(id, self.visible_cards))
        for c in self.cards:
            c.setVisible(id(c) in shown)
        for i, c in enumerate(self.visible_cards):
            self.grid.addWidget(c, i // cols, i % cols)
        for col in range(cols):
            self.grid.setColumnStretch(col, 1)
        for col in range(cols, 12):
            self.grid.setColumnStretch(col, 0)
        rows = -(-len(self.visible_cards) // cols)
        m = self.grid.contentsMargins()
        self.setMinimumHeight(rows * SwitchCard.H + max(0, rows - 1) * self.grid.spacing() + m.top() + m.bottom())
        self.updateGeometry()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._relayout()


# ------------------------------------------------------ keyboard visual ----

_KB_ROWS = [
    [("GRAVE", 1)] + [(str(d), 1) for d in "1234567890"] + [("MINUS", 1), ("EQUAL", 1), ("BACKSPACE", 2)],
    [("TAB", 1.5)] + [(c, 1) for c in "QWERTYUIOP"] + [("LEFTBRACE", 1), ("RIGHTBRACE", 1), ("BACKSLASH", 1.5)],
    [("CAPSLOCK", 1.75)] + [(c, 1) for c in "ASDFGHJKL"] + [("SEMICOLON", 1), ("APOSTROPHE", 1), ("ENTER", 2.25)],
    [("LEFTSHIFT", 2.25)] + [(c, 1) for c in "ZXCVBNM"] + [("COMMA", 1), ("DOT", 1), ("SLASH", 1), ("RIGHTSHIFT", 2.75)],
    [("LEFTCTRL", 1.25), ("LEFTMETA", 1.25), ("LEFTALT", 1.25), ("SPACE", 6.25), ("RIGHTALT", 1.25),
     ("RIGHTMETA", 1.25), ("COMPOSE", 1.25), ("RIGHTCTRL", 1.25)],
]
_KB_LEGENDS = {c: c for c in "QWERTYUIOPASDFGHJKLZXCVBNM1234567890"}


class KeyboardView(QWidget):
    """A miniature keyboard that lights up keys as they're pressed anywhere."""

    DECAY_S = 0.45

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(250, 90)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.held: set[str] = set()
        self.released: dict[str, float] = {}  # name -> release time
        self.muted = False
        self._timer = QTimer(self, interval=16, timeout=self._tick)

    def key_event(self, name: str, pressed: bool):
        if pressed:
            self.held.add(name)
            self.released.pop(name, None)
        else:
            self.held.discard(name)
            self.released[name] = time.monotonic()
        if not self._timer.isActive():
            self._timer.start()
        self.update()

    def _tick(self):
        now = time.monotonic()
        self.released = {k: t for k, t in self.released.items() if now - t < self.DECAY_S}
        if not self.released and not self.held:
            self._timer.stop()
        self.update()

    def heightForWidth(self, w: int) -> int:
        return int(w / 15 * 5)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        pad = 6.0
        unit = min((self.width() - 2 * pad) / 15.0, (self.height() - 2 * pad) / 5.0)
        ox = (self.width() - unit * 15) / 2
        oy = (self.height() - unit * 5) / 2
        p.setPen(QPen(qc("border_strong"), 1))
        p.setBrush(qc("case"))
        p.drawRoundedRect(QRectF(ox - pad, oy - pad, unit * 15 + 2 * pad, unit * 5 + 2 * pad).adjusted(0.5, 0.5, -0.5, -0.5), 8, 8)
        gap = max(1.5, unit * 0.1)
        now = time.monotonic()
        lit = qc("subtle" if self.muted else "accent")
        f = QFont(self.font())
        f.setPixelSize(max(7, int(unit * 0.32)))
        f.setWeight(QFont.Weight.Medium)
        p.setFont(f)
        for ri, row in enumerate(_KB_ROWS):
            x = ox
            for name, w in row:
                r = QRectF(x + gap / 2, oy + ri * unit + gap / 2, w * unit - gap, unit - gap)
                x += w * unit
                if name in self.held:
                    level = 1.0
                elif name in self.released:
                    level = max(0.0, 1.0 - (now - self.released[name]) / self.DECAY_S) ** 2
                else:
                    level = 0.0
                rad = unit * 0.16
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(qc("key_edge"))
                p.drawRoundedRect(r, rad, rad)
                top = r.adjusted(0, 0, 0, -max(1.5, unit * 0.08))
                if level > 0:
                    base = qc("key")
                    c = QColor(
                        int(base.red() + (lit.red() - base.red()) * level),
                        int(base.green() + (lit.green() - base.green()) * level),
                        int(base.blue() + (lit.blue() - base.blue()) * level),
                    )
                    if name in self.held:
                        top = top.translated(0, unit * 0.04)
                    p.setBrush(c)
                    p.setPen(Qt.PenStyle.NoPen)
                else:
                    p.setBrush(qc("key"))
                    p.setPen(QPen(qc("key_edge"), 1))
                p.drawRoundedRect(top.adjusted(0.5, 0.5, -0.5, -0.5), rad, rad)
                legend = _KB_LEGENDS.get(name)
                if legend and unit >= 18:
                    p.setPen(qc("on_accent") if level > 0.5 else qc("subtle"))
                    p.drawText(top, Qt.AlignmentFlag.AlignCenter, legend)
