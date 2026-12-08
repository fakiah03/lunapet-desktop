"""Lightweight animated floating pastel-purple heart particles for Stress Relief."""

from __future__ import annotations

import math
import random

from PySide6.QtCore import QPoint, Qt, QTimer
from PySide6.QtWidgets import QLabel, QWidget

from lunapet.sprites import render_pixel_icon


class FloatingHeart(QWidget):
    """A single tiny frameless pixel-art heart that floats upward and fades out."""

    def __init__(
        self,
        start_pos: QPoint,
        variant: str = "heart_purple",
        always_on_top: bool = True,
    ) -> None:
        super().__init__(None)
        flags = (
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowDoesNotAcceptFocus
            | Qt.WindowType.WindowTransparentForInput
        )
        if always_on_top:
            flags |= Qt.WindowType.WindowStaysOnTopHint
        self.setWindowFlags(flags)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)

        pixmap = render_pixel_icon(variant, scale=2)
        self.setFixedSize(pixmap.size())
        label = QLabel(self)
        label.setPixmap(pixmap)
        label.setFixedSize(pixmap.size())
        label.setStyleSheet("background: transparent;")

        self._base_x = float(start_pos.x())
        self._y = float(start_pos.y())
        self._step = 0
        self._max_steps = random.randint(24, 34)
        self._rise_speed = random.uniform(1.6, 2.5)
        self._sway_amp = random.uniform(4.0, 9.0)
        self._sway_phase = random.uniform(0.0, math.pi * 2)

        self.move(start_pos)
        self.show()

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(30)

    def _tick(self) -> None:
        self._step += 1
        if self._step >= self._max_steps:
            self._timer.stop()
            self.close()
            return

        self._y -= self._rise_speed
        dx = math.sin(self._step * 0.25 + self._sway_phase) * self._sway_amp
        self.move(int(self._base_x + dx), int(self._y))

        progress = self._step / self._max_steps
        self.setWindowOpacity(max(0.0, 1.0 - progress * progress))


def spawn_heart_burst(
    origin: QPoint,
    count: int = 4,
    always_on_top: bool = True,
) -> list[FloatingHeart]:
    """Release a joyful burst of pastel-purple pixel hearts around origin."""
    hearts: list[FloatingHeart] = []
    variants = ("heart_purple", "heart_lilac", "heart_purple", "sparkle")
    for i in range(count):
        offset_x = random.randint(-26, 26)
        offset_y = random.randint(-12, 10)
        pos = QPoint(origin.x() + offset_x, origin.y() + offset_y)
        hearts.append(
            FloatingHeart(
                pos,
                variant=variants[i % len(variants)],
                always_on_top=always_on_top,
            )
        )
    return hearts
