"""Cozy floating pastel speech bubble widget for LunaPet."""

from __future__ import annotations

from PySide6.QtCore import QEasingCurve, QPoint, QPropertyAnimation, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QGraphicsDropShadowEffect, QLabel, QVBoxLayout, QWidget

from lunapet.constants import COLORS


class SpeechBubble(QWidget):
    """Frameless rounded pastel speech bubble that floats gently above LunaPet."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.WindowDoesNotAcceptFocus
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 20)

        self.label = QLabel("")
        self.label.setWordWrap(True)
        self.label.setMaximumWidth(220)
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        font = QFont("Segoe UI", 9)
        font.setWeight(QFont.Weight.DemiBold)
        self.label.setFont(font)
        self.label.setStyleSheet(f"color: {COLORS['text_primary']}; background: transparent;")
        layout.addWidget(self.label)

        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(16)
        shadow.setOffset(0, 4)
        shadow.setColor(QColor(149, 117, 205, 75))
        self.setGraphicsEffect(shadow)

        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.timeout.connect(self.fade_out)

        self._fade_anim = QPropertyAnimation(self, b"windowOpacity", self)
        self._fade_anim.setDuration(260)
        self._fade_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._fade_anim.finished.connect(self._on_anim_finished)
        self._fading_out = False

    def set_always_on_top(self, on_top: bool) -> None:
        was_visible = self.isVisible()
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, on_top)
        if was_visible:
            self.show()

    def show_message(self, text: str, anchor_pos: QPoint, duration_ms: int = 4500) -> None:
        """Display a cozy message centered above anchor_pos."""
        self._hide_timer.stop()
        self._fade_anim.stop()
        self._fading_out = False

        self.label.setText(text)
        self.adjustSize()
        self.reposition(anchor_pos)

        self.setWindowOpacity(0.0)
        self.show()

        self._fade_anim.setStartValue(0.0)
        self._fade_anim.setEndValue(1.0)
        self._fade_anim.start()
        self._hide_timer.start(duration_ms)

    def reposition(self, anchor_pos: QPoint) -> None:
        """Keep the bubble nicely positioned above the pet within screen bounds."""
        x = anchor_pos.x() - self.width() // 2
        y = anchor_pos.y() - self.height() - 4

        screen = self.screen()
        if screen is not None:
            geo = screen.availableGeometry()
            x = max(geo.left() + 8, min(x, geo.right() - self.width() - 8))
            if y < geo.top() + 8:
                y = anchor_pos.y() + 132

        self.move(x, y)

    def fade_out(self) -> None:
        if not self.isVisible():
            return
        self._fading_out = True
        self._fade_anim.stop()
        self._fade_anim.setStartValue(self.windowOpacity())
        self._fade_anim.setEndValue(0.0)
        self._fade_anim.start()

    def _on_anim_finished(self) -> None:
        if self._fading_out:
            self.hide()
            self._fading_out = False

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()
        tail_h = 8
        rect_h = h - tail_h - 4
        radius = 14

        path = QPainterPath()
        path.addRoundedRect(4, 4, w - 8, rect_h, radius, radius)

        # Little centered speech tail pointing down to the cat
        mid_x = w / 2
        tail = QPainterPath()
        tail.moveTo(mid_x - 7, 4 + rect_h - 1)
        tail.lineTo(mid_x, h - 3)
        tail.lineTo(mid_x + 7, 4 + rect_h - 1)
        tail.closeSubpath()
        path = path.united(tail)

        painter.setBrush(QColor(COLORS["cloud"]))
        painter.setPen(QPen(QColor(COLORS["lavender"]), 2))
        painter.drawPath(path)
