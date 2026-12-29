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
    QFontMetrics,
    QIcon,
    QKeyEvent,
    QLinearGradient,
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
from switches import INK, PAPER, ink_on, mix, nice_name
from switches import color as switch_color
from theme import T, panel_stylesheet, qc, slider_stylesheet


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


# ------------------------------------------------------------------ caps ----


def draw_cap(p: QPainter, r: QRectF, color: str, depth: float = 0.0, highlight: float = 0.0) -> QRectF:
    """A keycap seen from slightly above: a dark skirt under a dished top face.

    depth 0..1 presses it down; highlight 0..1 lightens the face. Returns the face, for a legend."""
    u = r.width()
    travel = u * 0.075 * depth
    body = r.adjusted(0, travel, 0, 0)
    skirt = mix(color, INK, 0.34)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(mix(color, INK, 0.62)))
    p.drawRoundedRect(body, u * 0.17, u * 0.17)
    p.setBrush(QColor(skirt))
    p.drawRoundedRect(body.adjusted(0, 0, 0, -u * 0.035), u * 0.17, u * 0.17)
    face = QRectF(body.left() + u * 0.115, body.top() + u * 0.045, u * 0.77, u * 0.74)
    top = mix(color, PAPER, 0.16 + 0.3 * highlight)
    g = QLinearGradient(face.topLeft(), face.bottomLeft())
    g.setColorAt(0, QColor(mix(color, INK, 0.05)))
    g.setColorAt(1, QColor(top))
    p.setBrush(g)
    p.drawRoundedRect(face, u * 0.15, u * 0.15)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(QColor(mix(color, PAPER, 0.42)), max(1.0, u * 0.016)))
    p.drawRoundedRect(face, u * 0.15, u * 0.15)
    return face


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
        p.setBrush(qc("bg"))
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
        return QSize(46, 26)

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
        edge = qc("accent_edge" if self.isChecked() and self.isEnabled() else "subtle")
        if not self.isEnabled():
            on = qc("subtle")
        t = self._pos
        track = QColor(
            int(off.red() + (on.red() - off.red()) * t),
            int(off.green() + (on.green() - off.green()) * t),
            int(off.blue() + (on.blue() - off.blue()) * t),
        )
        if kbd_focus(self):
            p.setPen(QPen(qc("text"), 2))
        else:
            p.setPen(QPen(edge, 1))
        p.setBrush(track)
        p.drawRoundedRect(r, 8, 8)
        d = r.height() - 6
        x = r.left() + 3 + (r.width() - d - 6) * t
        knob = QRectF(x, r.top() + 3, d, d)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(0, 0, 0, 90))
        p.drawRoundedRect(knob, 5, 5)
        p.setBrush(QColor("#ffffff"))
        p.drawRoundedRect(knob.adjusted(0, 0, 0, -2.5), 5, 5)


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


class NavTab(_KbdFocusButton):
    """A page tab in the top bar; the current one is underlined in the switch's colour."""

    def __init__(self, text: str, shortcut: str = "", parent=None):
        super().__init__(parent)
        self.setText(text)
        self.setToolTip(shortcut)
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)

    def _font(self) -> QFont:
        f = QFont(self.font())
        f.setPixelSize(14)
        f.setWeight(QFont.Weight.DemiBold)
        return f

    def sizeHint(self) -> QSize:
        return QSize(QFontMetrics(self._font()).horizontalAdvance(self.text()) + 28, 40)

    def enterEvent(self, e):
        self.update()

    def leaveEvent(self, e):
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect())
        on = self.isChecked()
        p.setFont(self._font())
        p.setPen(qc("text" if on or self.underMouse() else "muted"))
        p.drawText(r, Qt.AlignmentFlag.AlignCenter, self.text())
        p.setPen(Qt.PenStyle.NoPen)
        if on:
            p.setPen(QPen(qc("accent_edge"), 1))
            p.setBrush(qc("accent"))
            p.drawRoundedRect(QRectF(14, r.height() - 6.5, r.width() - 28, 5), 2.5, 2.5)
        if kbd_focus(self):
            p.setPen(QPen(qc("text"), 1.5))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(r.adjusted(1, 1, -1, -1), 8, 8)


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


class SettingsGroup(QWidget):
    """A titled group: name and a one-line note on the left, its card of rows on the right."""

    def __init__(self, title: str, note: str, card: SettingsCard, parent=None):
        super().__init__(parent)
        h = QHBoxLayout(self)
        h.setContentsMargins(0, 0, 0, 22)
        h.setSpacing(28)
        side = QWidget()
        side.setFixedWidth(190)
        v = QVBoxLayout(side)
        v.setContentsMargins(0, 13, 0, 0)
        v.setSpacing(4)
        v.addWidget(label(title, "group"))
        if note:
            v.addWidget(label(note, "small", wrap=True))
        v.addStretch(1)
        h.addWidget(side)
        h.addWidget(card, 1, Qt.AlignmentFlag.AlignTop)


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
        self.refresh_theme()
        self.fmt = fmt
        self.readout = label(fmt(value), "value")
        self.readout.setFixedWidth(44)
        self.readout.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.slider.valueChanged.connect(self._changed)
        h.addWidget(self.slider)
        h.addWidget(self.readout)

    def refresh_theme(self):
        self.slider.setStyleSheet(slider_stylesheet())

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


class UpdateNotice(QFrame):
    """A newer version is out: how to install it, what changed, or not now."""

    def __init__(self, parent=None):
        super().__init__(parent, objectName="update")
        col = QVBoxLayout(self)
        col.setContentsMargins(16, 12, 12, 14)
        col.setSpacing(4)
        top = QHBoxLayout()
        top.setSpacing(8)
        self.title = label("", "updateTitle")
        self.later = QPushButton("Later", objectName="ghost")
        self.notes = QPushButton("What's new")
        self.copy = QPushButton("Copy command")
        top.addWidget(self.title, 1)
        for b in (self.later, self.notes, self.copy):
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            top.addWidget(b)
        col.addLayout(top)
        self.how = label("", "sub")
        col.addWidget(self.how)
        self.command = label("", "mono")
        self.command.setTextFormat(Qt.TextFormat.PlainText)
        self.command.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        col.addWidget(self.command)


# --------------------------------------------------------- switch cards ----


class SwitchCap(_KbdFocusButton):
    """One switch in the tray: its keycap, which presses down, and its name."""
    favorite_clicked = pyqtSignal(str)
    preview_clicked = pyqtSignal(str)

    H = 112
    CAP = 62

    def __init__(self, name: str, takes: int, has_release: bool, tone: str, parent=None):
        super().__init__(parent)
        self.name = name
        self.title = nice_name(name)
        self.color = switch_color(name)
        self.active = False
        self.favorite = False
        self.setAccessibleName(self.title)
        self.setFixedHeight(self.H)
        self.setMinimumWidth(96)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setMouseTracking(True)
        self.setToolTip(f"{self.title}: {tone.lower()}, {takes} take{'s' if takes != 1 else ''}"
                        + (" with release" if has_release else ""))
        self._depth = 0.0
        self._timer = QTimer(self, interval=16, timeout=self._spring)
        self.pressed.connect(self._timer.start)
        self.released.connect(self._timer.start)

    def set_active(self, on: bool):
        self.active = on
        self._timer.start()

    def _spring(self):
        # Down is instant, like a real key; coming back up eases.
        target = 1.0 if self.isDown() else (0.75 if self.active else 0.0)
        self._depth = target if target > self._depth else max(target, self._depth - 0.14)
        if self._depth == target:
            self._timer.stop()
        self.update()

    # hot zones, on either side of the cap
    def _star_rect(self) -> QRectF:
        return QRectF(self.width() / 2 + self.CAP / 2 - 8, 2, 24, 24)

    def _play_rect(self) -> QRectF:
        return QRectF(self.width() / 2 - self.CAP / 2 - 16, 2, 24, 24)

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
                self._depth = 1.0
                self._timer.start()
                self.preview_clicked.emit(self.name)
                return
        super().mousePressEvent(e)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        hover = self.underMouse()
        mouse = self.mapFromGlobal(self.cursor().pos()).toPointF() if hover else QPointF(-1, -1)
        cx = self.width() / 2

        cap = QRectF(cx - self.CAP / 2, 12, self.CAP, self.CAP)
        draw_cap(p, cap, self.color, self._depth, 0.35 if hover and not self.active else 0.0)

        f = QFont(self.font())
        f.setPixelSize(12)
        f.setWeight(QFont.Weight.Bold if self.active else QFont.Weight.Medium)
        p.setFont(f)
        fm = p.fontMetrics()
        title = fm.elidedText(self.title, Qt.TextElideMode.ElideRight, self.width() - 12)
        text = QRectF(0, 84, self.width(), 22)
        if self.active:
            tw = min(self.width(), fm.horizontalAdvance(title) + 18)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(qc("text"))
            p.drawRoundedRect(QRectF(cx - tw / 2, 84, tw, 22), 7, 7)
        p.setPen(qc("bg" if self.active else "text" if hover else "muted"))
        p.drawText(text, Qt.AlignmentFlag.AlignCenter, title)
        if kbd_focus(self):
            p.setPen(QPen(qc("text"), 1.5))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 10, 10)

        for rect, ic, show in ((self._star_rect(), "star_on" if self.favorite else "star", self.favorite or hover),
                               (self._play_rect(), "play", hover)):
            if not show:
                continue
            over = rect.contains(mouse)
            p.setPen(QPen(qc("border_strong"), 1))
            p.setBrush(qc("text" if over else "surface"))
            p.drawRoundedRect(rect.adjusted(0.5, 0.5, -0.5, -0.5), 7, 7)
            draw_icon(p, ic, rect.adjusted(6, 6, -6, -6), qc("bg" if over else "text"))


class CardGrid(QWidget):
    """Responsive grid: as many columns as fit at the cards' minimum width."""

    def __init__(self, min_card_w: int = 100, spacing: int = 6, parent=None):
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
        for col in range(cols, 40):
            self.grid.setColumnStretch(col, 0)
        rows = -(-len(self.visible_cards) // cols)
        m = self.grid.contentsMargins()
        self.setMinimumHeight(rows * SwitchCap.H + max(0, rows - 1) * self.grid.spacing() + m.top() + m.bottom())
        self.updateGeometry()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._relayout()


# ------------------------------------------------------- coloured panel ----


class SwitchPanel(QFrame):
    """A panel filled with the active switch's colour; it fades when the switch changes."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._color = QColor(T["cap"])
        self._anim = QVariantAnimation(self, duration=260, easingCurve=QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._tick)
        self.setStyleSheet(panel_stylesheet())

    def _tick(self, c):
        self._color = QColor(c)
        self.update()

    def refresh_color(self):
        new = QColor(T["cap"])
        self.setStyleSheet(panel_stylesheet())
        self._anim.stop()
        if self.isVisible() and new != self._color:
            self._anim.setStartValue(self._color)
            self._anim.setEndValue(new)
            self._anim.start()
        else:
            self._tick(new)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(QColor(mix(self._color.name(), T["text"], 0.14)), 1))
        p.setBrush(self._color)
        p.drawRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 18, 18)


class Waveform(QWidget):
    """The active switch's press and release, drawn from the samples at their real levels."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.press: list[float] = []
        self.release: list[float] = []
        self.release_level = 1.0
        self.setMinimumHeight(96)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        gap = 28.0
        half = (self.width() - gap) / 2
        f = QFont(self.font())
        f.setPixelSize(12)
        f.setWeight(QFont.Weight.DemiBold)
        p.setFont(f)
        off = not self.release or self.release_level <= 0
        for i, (title, peaks, level) in enumerate((("Press", self.press, 1.0),
                                                   ("Release, off" if off else "Release", self.release, self.release_level))):
            left = i * (half + gap)
            p.setPen(qc("cap_ink"))
            p.drawText(QRectF(left, 0, half, 18), Qt.AlignmentFlag.AlignVCenter, title)
            area = QRectF(left, 24, half, self.height() - 24)
            n = len(peaks)
            if not n:
                continue
            step = area.width() / n
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(qc("cap_ink"))
            for j, v in enumerate(peaks):
                h = max(3.0, v * level * area.height())
                p.drawRoundedRect(QRectF(area.left() + j * step, area.center().y() - h / 2, step * 0.6, h),
                                  step * 0.3, step * 0.3)


# ------------------------------------------------------ keyboard visual ----

_KB_ROWS = [
    [("GRAVE", 1)] + [(str(d), 1) for d in "1234567890"] + [("MINUS", 1), ("EQUAL", 1), ("BACKSPACE", 2)],
    [("TAB", 1.5)] + [(c, 1) for c in "QWERTYUIOP"] + [("LEFTBRACE", 1), ("RIGHTBRACE", 1), ("BACKSLASH", 1.5)],
    [("CAPSLOCK", 1.75)] + [(c, 1) for c in "ASDFGHJKL"] + [("SEMICOLON", 1), ("APOSTROPHE", 1), ("ENTER", 2.25)],
    [("LEFTSHIFT", 2.25)] + [(c, 1) for c in "ZXCVBNM"] + [("COMMA", 1), ("DOT", 1), ("SLASH", 1), ("RIGHTSHIFT", 2.75)],
    [("LEFTCTRL", 1.25), ("LEFTMETA", 1.25), ("LEFTALT", 1.25), ("SPACE", 6.25), ("RIGHTALT", 1.25),
     ("RIGHTMETA", 1.25), ("COMPOSE", 1.25), ("RIGHTCTRL", 1.25)],
]
_KB_LEGENDS = {c: c for c in "QWERTYUIOPASDFGHJKLZXCVBNM1234567890"} | {
    "GRAVE": "`", "MINUS": "-", "EQUAL": "=", "LEFTBRACE": "[", "RIGHTBRACE": "]", "BACKSLASH": "\\",
    "SEMICOLON": ";", "APOSTROPHE": "'", "COMMA": ",", "DOT": ".", "SLASH": "/",
}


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

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        pad = 8.0
        unit = min((self.width() - 2 * pad) / 15.0, (self.height() - 2 * pad) / 5.0)
        ox = self.width() - unit * 15 - pad  # right-aligned in its panel
        oy = (self.height() - unit * 5) / 2
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(qc("kb_case"))
        p.drawRoundedRect(QRectF(ox - pad, oy - pad, unit * 15 + 2 * pad, unit * 5 + 2 * pad), 12, 12)
        gap = max(1.5, unit * 0.08)
        now = time.monotonic()
        f = QFont(self.font())
        f.setPixelSize(max(7, int(unit * 0.33)))
        f.setWeight(QFont.Weight.DemiBold)
        p.setFont(f)
        for ri, row in enumerate(_KB_ROWS):
            x = ox
            for name, w in row:
                r = QRectF(x + gap / 2, oy + ri * unit + gap / 2, w * unit - gap, unit - gap)
                x += w * unit
                held = name in self.held
                level = 0.0
                if held:
                    level = 1.0
                elif name in self.released:
                    level = max(0.0, 1.0 - (now - self.released[name]) / self.DECAY_S) ** 2
                legend = _KB_LEGENDS.get(name)
                kind = "alpha" if legend or name == "SPACE" else "enter" if name == "ENTER" else "mod"
                base = T[f"kb_{kind}"]
                lit = T["kb_mod" if self.muted else "kb_lit"] if kind == "alpha" else mix(base, PAPER, 0.35)
                color = mix(base, lit, level)
                rad = unit * 0.16
                lift = max(2.0, unit * 0.11)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(mix(color, INK, 0.36)))
                p.drawRoundedRect(r.adjusted(0, lift * 0.7 if held else 0, 0, 0), rad, rad)
                top = r.adjusted(0, 0, 0, -lift).translated(0, lift * 0.7 if held else 0)
                p.setBrush(QColor(color))
                p.drawRoundedRect(top, rad, rad)
                if legend and unit >= 16:
                    p.setPen(QColor(ink_on(color)))
                    p.drawText(top, Qt.AlignmentFlag.AlignCenter, legend)
