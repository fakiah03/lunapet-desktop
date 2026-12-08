"""Render Luna from the original artwork with animated props and accessories."""

from __future__ import annotations

import sys
from functools import lru_cache
from pathlib import Path

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QImage, QPainter, QPixmap, QTransform

from lunapet.constants import (
    ALL_STATES,
    SPRITE_LOGICAL_SIZE,
    SPRITE_SCALE,
    STATE_EATING,
    STATE_HAPPY,
    STATE_IDLE,
    STATE_PLAYING,
    STATE_SAD,
    STATE_LOVE,
    STATE_CELEBRATE,
    STATE_CODING,
    STATE_SLEEPING,
    STATE_WALKING,
    STATE_STRETCH,
    STATE_GROOM,
    STATE_WAVE,
    STATE_POUNCE,
    STATE_YAWN,
    STATE_CURIOUS,
)

# Pixel-art palette
C_OUTLINE = QColor("#5E4B7A")
C_FUR = QColor("#CDB4DB")
C_FUR_LIGHT = QColor("#E0BBE4")
C_BELLY = QColor("#F3E8FF")
C_CREAM = QColor("#FAF5FF")
C_ACCENT = QColor("#9575CD")
C_EYE = QColor("#3D2C54")
C_BLUSH = QColor("#F4A6C1")
C_NOSE = QColor("#E892B3")
C_TEAR = QColor("#A8D8FF")
C_GOLD = QColor("#F7D070")
C_GOLD_DARK = QColor("#D9A84E")
C_RIBBON = QColor("#F4A6C1")
C_RIBBON_DARK = QColor("#D87A9E")
C_FLOWER = QColor("#FAF5FF")
C_GLASSES = QColor("#7E57C2")
C_LENS = QColor(243, 232, 255, 160)
C_SHADOW = QColor(94, 75, 122, 48)
C_COAT = QColor("#C6B0EB")
C_COAT_LIGHT = QColor("#E2D3FA")
C_COAT_SHADE = QColor("#A991D4")


class PixelCanvas:
    """Tiny helper for crisp pixel-art drawing on a 32x32 transparent QImage."""

    def __init__(self, size: int = SPRITE_LOGICAL_SIZE) -> None:
        self.size = size
        self.image = QImage(size, size, QImage.Format.Format_ARGB32)
        self.image.fill(Qt.GlobalColor.transparent)

    def px(self, x: int, y: int, color: QColor) -> None:
        if 0 <= x < self.size and 0 <= y < self.size:
            self.image.setPixelColor(x, y, color)

    def rect(self, x: int, y: int, w: int, h: int, color: QColor) -> None:
        for py in range(y, y + h):
            for px in range(x, x + w):
                self.px(px, py, color)

    def hline(self, x1: int, x2: int, y: int, color: QColor) -> None:
        for px in range(x1, x2 + 1):
            self.px(px, y, color)

    def vline(self, x: int, y1: int, y2: int, color: QColor) -> None:
        for py in range(y1, y2 + 1):
            self.px(x, py, color)

    def to_pixmap(self, scale: int = SPRITE_SCALE, flip_x: bool = False) -> QPixmap:
        img = self.image
        if flip_x:
            img = img.transformed(QTransform().scale(-1, 1))
        scaled = img.scaled(
            self.size * scale,
            self.size * scale,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.FastTransformation,
        )
        return QPixmap.fromImage(scaled)


def _draw_heart(c: PixelCanvas, x: int, y: int, color: QColor = C_BLUSH) -> None:
    pts = [
        (1, 0), (3, 0),
        (0, 1), (1, 1), (2, 1), (3, 1), (4, 1),
        (1, 2), (2, 2), (3, 2),
        (2, 3),
    ]
    for dx, dy in pts:
        c.px(x + dx, y + dy, color)


def _draw_sparkle(c: PixelCanvas, x: int, y: int, color: QColor = C_GOLD) -> None:
    c.px(x + 1, y, color)
    c.px(x, y + 1, color)
    c.px(x + 1, y + 1, C_CREAM)
    c.px(x + 2, y + 1, color)
    c.px(x + 1, y + 2, color)


def _draw_z(c: PixelCanvas, x: int, y: int, small: bool = False) -> None:
    if small:
        c.hline(x, x + 2, y, C_ACCENT)
        c.px(x + 1, y + 1, C_ACCENT)
        c.hline(x, x + 2, y + 2, C_ACCENT)
    else:
        c.hline(x, x + 3, y, C_ACCENT)
        c.px(x + 2, y + 1, C_ACCENT)
        c.px(x + 1, y + 2, C_ACCENT)
        c.hline(x, x + 3, y + 3, C_ACCENT)


def _draw_accessory(c: PixelCanvas, accessory: str, hx: int, hy: int) -> None:
    """Render an unlockable pixel-art accessory anchored to the cat's head."""
    if accessory == "none":
        return

    if accessory in ("ribbon", "lavender_bow"):
        # Sweet pink-lavender bow near right ear
        rx, ry = hx + 9, hy - 2
        bow = C_COAT if accessory == "lavender_bow" else C_RIBBON
        c.rect(rx, ry, 2, 2, bow)
        c.rect(rx + 3, ry, 2, 2, bow)
        c.px(rx + 2, ry + 1, C_RIBBON_DARK)
        c.px(rx + 1, ry + 2, C_RIBBON_DARK)
        c.px(rx + 3, ry + 2, C_RIBBON_DARK)

    elif accessory == "flower":
        # Pastel blossom on left ear
        fx, fy = hx + 2, hy - 1
        c.px(fx, fy - 1, C_FLOWER)
        c.px(fx - 1, fy, C_FLOWER)
        c.px(fx + 1, fy, C_FLOWER)
        c.px(fx, fy + 1, C_FLOWER)
        c.px(fx, fy, C_GOLD)

    elif accessory == "glasses":
        # Cute round lavender-tinted coding glasses
        gy = hy + 4
        # Left frame
        c.hline(hx + 3, hx + 6, gy, C_GLASSES)
        c.hline(hx + 3, hx + 6, gy + 3, C_GLASSES)
        c.vline(hx + 3, gy, gy + 3, C_GLASSES)
        c.vline(hx + 6, gy, gy + 3, C_GLASSES)
        c.rect(hx + 4, gy + 1, 2, 2, C_LENS)
        # Bridge
        c.hline(hx + 7, hx + 8, gy + 1, C_GLASSES)
        # Right frame
        c.hline(hx + 9, hx + 12, gy, C_GLASSES)
        c.hline(hx + 9, hx + 12, gy + 3, C_GLASSES)
        c.vline(hx + 9, gy, gy + 3, C_GLASSES)
        c.vline(hx + 12, gy, gy + 3, C_GLASSES)
        c.rect(hx + 10, gy + 1, 2, 2, C_LENS)

    elif accessory == "wizard_hat":
        # Cozy pastel starlight witch/wizard hat
        wx, wy = hx + 3, hy - 6
        # Brim
        c.hline(wx - 1, wx + 9, wy + 6, C_OUTLINE)
        c.hline(wx, wx + 8, wy + 5, C_ACCENT)
        # Cone
        c.rect(wx + 1, wy + 4, 7, 1, C_ACCENT)
        c.rect(wx + 2, wy + 3, 5, 1, C_ACCENT)
        c.rect(wx + 3, wy + 2, 4, 1, C_ACCENT)
        c.rect(wx + 4, wy + 1, 3, 1, C_ACCENT)
        c.px(wx + 6, wy, C_ACCENT)
        # Gold band & star
        c.hline(wx + 1, wx + 7, wy + 5, C_GOLD)
        c.px(wx + 4, wy + 3, C_GOLD)

    elif accessory == "flower_crown":
        c.hline(hx + 2, hx + 12, hy, C_ACCENT)
        for x in (hx + 3, hx + 7, hx + 11):
            _draw_sparkle(c, x - 1, hy - 2, C_RIBBON)
    elif accessory == "graduation_cap":
        c.hline(hx + 2, hx + 12, hy - 2, C_OUTLINE)
        c.rect(hx + 4, hy - 3, 7, 3, C_ACCENT)
        c.vline(hx + 12, hy - 2, hy + 1, C_GOLD)
    elif accessory == "headphones":
        c.hline(hx + 3, hx + 12, hy, C_OUTLINE)
        c.rect(hx + 1, hy + 2, 3, 5, C_GLASSES)
        c.rect(hx + 12, hy + 2, 3, 5, C_GLASSES)
    elif accessory == "star_glasses":
        c.hline(hx + 5, hx + 11, hy + 6, C_GOLD_DARK)
        _draw_sparkle(c, hx + 4, hy + 5)
        _draw_sparkle(c, hx + 10, hy + 5)
    elif accessory == "crown":
        # Tiny golden royal crown with violet gem
        cx, cy = hx + 4, hy - 4
        c.hline(cx, cx + 6, cy + 3, C_GOLD_DARK)
        c.hline(cx, cx + 6, cy + 2, C_GOLD)
        c.px(cx, cy, C_GOLD)
        c.px(cx, cy + 1, C_GOLD)
        c.px(cx + 3, cy - 1, C_GOLD)
        c.px(cx + 3, cy, C_GOLD)
        c.px(cx + 3, cy + 1, C_GOLD)
        c.px(cx + 6, cy, C_GOLD)
        c.px(cx + 6, cy + 1, C_GOLD)
        # Center violet gem
        c.px(cx + 3, cy + 2, C_ACCENT)


def _draw_yarn_ball(c: PixelCanvas, frame: int) -> None:
    """Draw a cute bouncing pastel-purple yarn ball for Play animation."""
    yx = 22 + (1 if frame in (1, 2) else 0)
    yy = 23 + (-1 if frame in (1, 3) else 0)
    c.hline(yx + 1, yx + 4, yy, C_OUTLINE)
    c.rect(yx, yy + 1, 6, 4, C_OUTLINE)
    c.hline(yx + 1, yx + 4, yy + 5, C_OUTLINE)
    c.rect(yx + 1, yy + 1, 4, 4, C_ACCENT)
    c.px(yx + 2, yy + 2, C_FUR_LIGHT)
    c.px(yx + 3, yy + 3, C_FUR_LIGHT)
    c.px(yx + 2, yy + 3, C_CREAM)
    c.px(yx + 6, yy + 4, C_ACCENT)
    c.px(yx + 7, yy + 5, C_FUR)


@lru_cache(maxsize=1)
def _get_base_asset() -> QImage:
    root = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    path = root / "assets" / "luna_base.png"
    image = QImage(str(path))
    if image.isNull() or not image.hasAlphaChannel():
        raise RuntimeError(f"Luna's transparent artwork could not be loaded: {path}")

    return image.copy(_visible_bounds(image))


def _visible_bounds(image: QImage):
    """Measure the silhouette while ignoring stray low-alpha pixels."""
    from PySide6.QtCore import QRect

    alpha = image.convertToFormat(QImage.Format.Format_Alpha8)
    pixels = alpha.constBits()
    left, right, top, bottom = alpha.width(), -1, alpha.height(), -1
    for y in range(alpha.height()):
        offset = y * alpha.bytesPerLine()
        visible = [x for x, opacity in enumerate(pixels[offset:offset + alpha.width()]) if opacity > 32]
        if visible:
            left, right = min(left, visible[0]), max(right, visible[-1])
            top, bottom = min(top, y), y
    if right < left:
        raise RuntimeError("A Luna animation frame is fully transparent.")
    left, top = max(0, left - 4), max(0, top - 4)
    right, bottom = min(image.width() - 1, right + 4), min(image.height() - 1, bottom + 4)
    return QRect(left, top, right - left + 1, bottom - top + 1)


_POSE_ROWS = {
    STATE_WALKING: (65, 272),
    STATE_EATING: (462, 220),
    STATE_SLEEPING: (813, 202),
}

_GESTURE_ROWS = {
    STATE_STRETCH: ("stretch-groom-wave.png", 0),
    STATE_GROOM: ("stretch-groom-wave.png", 1),
    STATE_WAVE: ("stretch-groom-wave.png", 2),
    STATE_POUNCE: ("pounce-yawn-curious.png", 0),
    STATE_YAWN: ("pounce-yawn-curious.png", 1),
    STATE_CURIOUS: ("pounce-yawn-curious.png", 2),
}


@lru_cache(maxsize=3)
def _get_pose_sheet(filename: str) -> QImage:
    root = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    path = root / "assets" / "animations" / filename
    sheet = QImage(str(path))
    if sheet.isNull() or not sheet.hasAlphaChannel():
        raise RuntimeError(f"Luna's animation sheet could not be loaded: {path}")
    return sheet


@lru_cache(maxsize=len(_GESTURE_ROWS))
def _get_gesture_frames(state: str) -> tuple[QImage, ...]:
    filename, row = _GESTURE_ROWS[state]
    sheet = _get_pose_sheet(filename)
    width, height = sheet.width() // 4, sheet.height() // 3
    cells = [
        sheet.copy(column * width, row * height, width, height)
        for column in range(4)
    ]
    # Use one crop for the entire gesture so body movement stays visible.
    bounds = _visible_bounds(cells[0])
    for cell in cells[1:]:
        bounds = bounds.united(_visible_bounds(cell))
    return tuple(cell.copy(bounds) for cell in cells)


def _render_asset_frame(
    base_img: QImage,
    state: str,
    frame: int,
    accessory: str = "none",
    facing_left: bool = False,
    scale: int = SPRITE_SCALE,
) -> QPixmap:
    """Animate the exact Luna PNG asset with smooth squash-stretch, tilt, props & accessories."""
    canvas_px = SPRITE_LOGICAL_SIZE * scale
    out = QImage(canvas_px, canvas_px, QImage.Format.Format_ARGB32)
    out.fill(Qt.GlobalColor.transparent)

    f = frame % 4
    sx = 1.0
    sy = 1.0
    dy = 0.0
    angle = 0.0

    if state == STATE_IDLE:
        sy = (1.0, 1.025, 1.0, 0.98)[f]
        sx = (1.0, 0.985, 1.0, 1.015)[f]
        dy = (0.0, -1.0, 0.0, 1.0)[f] * (scale / 4.0)
    elif state in (STATE_HAPPY, STATE_CELEBRATE):
        dy = (0.0, -7.0, 0.0, -5.0)[f] * (scale / 4.0)
        sy = (0.96, 1.05, 0.97, 1.04)[f]
        sx = (1.04, 0.96, 1.03, 0.97)[f]
    elif state == STATE_PLAYING:
        dy = (-2.0, -6.0, -2.0, -4.0)[f] * (scale / 4.0)
        angle = (-4.0, 5.0, -4.0, 3.0)[f]
    elif state == STATE_SAD:
        sy = (0.95, 0.93, 0.95, 0.94)[f]
        dy = 3.0 * (scale / 4.0)
        angle = (-2.0, -3.0, -2.0, -1.0)[f]

    if state in _POSE_ROWS:
        top, height = _POSE_ROWS[state]
        cat_src = _get_pose_sheet("luna-poses.png").copy(f * 362 + 19, top, 324, height)
        if facing_left != (state == STATE_EATING):
            cat_src = cat_src.transformed(QTransform().scale(-1, 1))
        sy = (1.0, 1.025, 1.0, 0.985)[f] if state == STATE_SLEEPING else 1.0
        # All three animations share a scale and ground line.
        target_w = canvas_px * 0.86
        target_h = target_w * height / cat_src.width()
    elif state in _GESTURE_ROWS:
        cat_src = _get_gesture_frames(state)[f]
        if facing_left:
            cat_src = cat_src.transformed(QTransform().scale(-1, 1))
        ratio = min(canvas_px * 0.88 / cat_src.width(), canvas_px * 0.79 / cat_src.height())
        target_w, target_h = cat_src.width() * ratio, cat_src.height() * ratio
    else:
        cat_src = base_img.transformed(QTransform().scale(-1, 1)) if facing_left else base_img
        target_h = canvas_px * 0.78
        target_w = target_h * cat_src.width() / cat_src.height()

    painter = QPainter(out)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

    # Soft lavender ground shadow
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(94, 75, 122, 42))
    shadow_w = target_w * 0.72
    shadow_h = max(4.0, canvas_px * 0.07)
    painter.drawEllipse(
        QRectF((canvas_px - shadow_w) / 2.0, canvas_px - shadow_h - 3.0, shadow_w, shadow_h)
    )

    # Draw Luna sprite anchored near the bottom center
    cx = canvas_px / 2.0
    bottom_y = canvas_px - 6.0 + dy

    painter.save()
    painter.translate(cx, bottom_y)
    if angle:
        painter.rotate(angle)
    painter.scale(sx, sy)
    draw_rect = QRectF(-target_w / 2.0, -target_h, target_w, target_h)
    painter.drawImage(draw_rect, cat_src)
    painter.restore()

    # Overlay crisp pixel-art props, effects & unlockable accessories
    overlay = PixelCanvas(SPRITE_LOGICAL_SIZE)
    if state in (STATE_HAPPY, STATE_CELEBRATE):
        if f in (0, 2):
            _draw_heart(overlay, 2, 3)
            _draw_sparkle(overlay, 26, 5)
        else:
            _draw_heart(overlay, 2, 1)
            _draw_sparkle(overlay, 25, 3)
        if state == STATE_CELEBRATE:
            for x, y in ((5, 7), (27, 8), (24, 2), (8, 4)):
                overlay.px(x, y + f, C_BLUSH)
                overlay.px(x + 1, y + f + 1, C_ACCENT)
    elif state == STATE_LOVE:
        _draw_heart(overlay, 16, 22, C_RIBBON)
        _draw_heart(overlay, 24, 7 - f, C_RIBBON)
    elif state == STATE_CODING:
        overlay.rect(19, 19, 11, 8, C_OUTLINE)
        overlay.rect(20, 20, 9, 6, C_ACCENT)
        overlay.hline(17, 30, 27, C_COAT_SHADE)
        overlay.px(24, 22, C_CREAM)
        overlay.px(25, 23, C_CREAM)
        overlay.px(21 + f, 25, C_BLUSH)
    elif state in (STATE_PLAYING, STATE_POUNCE):
        _draw_yarn_ball(overlay, f)
        if f in (0, 2):
            _draw_sparkle(overlay, 3, 5)
    elif state == STATE_SLEEPING:
        if f == 0:
            _draw_z(overlay, 24, 6, small=True)
        elif f == 1:
            _draw_z(overlay, 25, 4, small=True)
            _draw_z(overlay, 22, 9, small=True)
        elif f == 2:
            _draw_z(overlay, 25, 3, small=False)
            _draw_z(overlay, 22, 8, small=True)
        else:
            _draw_z(overlay, 25, 2, small=False)

    # Unlockable accessories anchored cleanly on Luna's head
    if accessory != "none":
        acc_hx, acc_hy = {
            STATE_WALKING: (13, 9),
            STATE_EATING: (12, 13),
            STATE_SLEEPING: (8, 16),
        }.get(state, (9, 6))
        _draw_accessory(overlay, accessory, acc_hx, acc_hy)

    overlay_pm = overlay.to_pixmap(scale=scale, flip_x=facing_left)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, False)
    painter.drawPixmap(0, 0, overlay_pm)
    painter.end()

    return QPixmap.fromImage(out)


def render_frame(
    state: str,
    frame: int,
    accessory: str = "none",
    facing_left: bool = False,
    scale: int = SPRITE_SCALE,
) -> QPixmap:
    """Render an animation frame from Luna's required character asset."""
    return _render_asset_frame(_get_base_asset(), state, frame, accessory, facing_left, scale)


class SpriteManager:
    """Caches generated pixel-art animation frames for fast, lightweight playback."""

    def __init__(self, scale: int = SPRITE_SCALE) -> None:
        self.scale = scale
        self._cache: dict[tuple[str, str, bool], list[QPixmap]] = {}

    def get_frames(
        self,
        state: str,
        accessory: str = "none",
        facing_left: bool = False,
    ) -> list[QPixmap]:
        if state not in ALL_STATES:
            state = STATE_IDLE
        key = (state, accessory, facing_left)
        if key not in self._cache:
            self._cache[key] = [
                render_frame(state, i, accessory=accessory, facing_left=facing_left, scale=self.scale)
                for i in range(4)
            ]
        return self._cache[key]

    def get_frame(
        self,
        state: str,
        frame_index: int,
        accessory: str = "none",
        facing_left: bool = False,
    ) -> QPixmap:
        frames = self.get_frames(state, accessory=accessory, facing_left=facing_left)
        return frames[frame_index % len(frames)]

    def create_app_icon(self) -> QIcon:
        """Create a crisp pastel cat icon for the system tray and dialogs."""
        pixmap = render_frame(STATE_IDLE, 0, scale=2)
        return QIcon(pixmap.copy(16, 6, 34, 34))


def render_pixel_icon(icon_name: str, scale: int = 2) -> QPixmap:
    """Render a crisp 12x12 pixel-art pastel icon for dialogs & particles."""
    c = PixelCanvas(12)

    if icon_name == "heart_purple":
        pts = [
            (2, 2), (3, 2), (8, 2), (9, 2),
            (1, 3), (2, 3), (3, 3), (4, 3), (7, 3), (8, 3), (9, 3), (10, 3),
            (1, 4), (2, 4), (3, 4), (4, 4), (5, 4), (6, 4), (7, 4), (8, 4), (9, 4), (10, 4),
            (2, 5), (3, 5), (4, 5), (5, 5), (6, 5), (7, 5), (8, 5), (9, 5),
            (3, 6), (4, 6), (5, 6), (6, 6), (7, 6), (8, 6),
            (4, 7), (5, 7), (6, 7), (7, 7),
            (5, 8), (6, 8),
        ]
        for x, y in pts:
            c.px(x, y, C_ACCENT)
        c.px(2, 3, C_CREAM)
        c.px(3, 4, C_FUR_LIGHT)

    elif icon_name == "heart_lilac":
        pts = [
            (2, 2), (3, 2), (8, 2), (9, 2),
            (1, 3), (2, 3), (3, 3), (4, 3), (7, 3), (8, 3), (9, 3), (10, 3),
            (1, 4), (2, 4), (3, 4), (4, 4), (5, 4), (6, 4), (7, 4), (8, 4), (9, 4), (10, 4),
            (2, 5), (3, 5), (4, 5), (5, 5), (6, 5), (7, 5), (8, 5), (9, 5),
            (3, 6), (4, 6), (5, 6), (6, 6), (7, 6), (8, 6),
            (4, 7), (5, 7), (6, 7), (7, 7),
            (5, 8), (6, 8),
        ]
        for x, y in pts:
            c.px(x, y, C_FUR_LIGHT)
        c.px(2, 3, C_CREAM)
        c.px(8, 3, C_BLUSH)

    elif icon_name == "calendar":
        c.rect(1, 2, 10, 9, C_OUTLINE)
        c.rect(2, 3, 8, 2, C_ACCENT)
        c.rect(2, 5, 8, 5, C_CREAM)
        c.px(3, 1, C_OUTLINE)
        c.px(8, 1, C_OUTLINE)
        c.px(4, 7, C_BLUSH)
        c.px(7, 7, C_ACCENT)
        c.px(4, 8, C_ACCENT)

    elif icon_name == "clock":
        c.hline(3, 8, 1, C_OUTLINE)
        c.hline(3, 8, 10, C_OUTLINE)
        c.vline(1, 3, 8, C_OUTLINE)
        c.vline(10, 3, 8, C_OUTLINE)
        c.rect(2, 2, 8, 8, C_CREAM)
        c.vline(5, 3, 6, C_ACCENT)
        c.hline(5, 8, 6, C_ACCENT)
        c.px(5, 6, C_BLUSH)

    elif icon_name == "coin":
        c.hline(3, 8, 1, C_GOLD_DARK)
        c.hline(3, 8, 10, C_GOLD_DARK)
        c.vline(2, 2, 9, C_GOLD_DARK)
        c.vline(9, 2, 9, C_GOLD_DARK)
        c.rect(3, 2, 6, 8, C_GOLD)
        c.vline(5, 4, 7, C_CREAM)
        c.px(6, 4, C_CREAM)

    elif icon_name == "water":
        c.px(5, 1, C_ACCENT)
        c.px(6, 1, C_ACCENT)
        c.rect(4, 2, 4, 2, C_TEAR)
        c.rect(3, 4, 6, 4, C_TEAR)
        c.rect(4, 8, 4, 2, C_TEAR)
        c.px(4, 5, C_CREAM)
        c.px(4, 6, C_CREAM)

    elif icon_name == "gear":
        c.rect(4, 1, 4, 10, C_ACCENT)
        c.rect(1, 4, 10, 4, C_ACCENT)
        c.rect(3, 3, 6, 6, C_FUR_LIGHT)
        c.rect(4, 4, 4, 4, C_CREAM)

    elif icon_name == "trophy":
        c.rect(2, 2, 8, 4, C_GOLD)
        c.rect(3, 6, 6, 2, C_GOLD)
        c.rect(5, 8, 2, 2, C_GOLD_DARK)
        c.hline(3, 8, 10, C_GOLD_DARK)
        c.px(1, 3, C_GOLD_DARK)
        c.px(10, 3, C_GOLD_DARK)
        c.px(4, 3, C_CREAM)

    elif icon_name == "envelope":
        c.rect(1, 2, 10, 8, C_OUTLINE)
        c.rect(2, 3, 8, 6, C_CREAM)
        c.px(2, 3, C_ACCENT)
        c.px(3, 4, C_ACCENT)
        c.px(4, 5, C_ACCENT)
        c.px(5, 6, C_BLUSH)
        c.px(6, 6, C_BLUSH)
        c.px(7, 5, C_ACCENT)
        c.px(8, 4, C_ACCENT)
        c.px(9, 3, C_ACCENT)

    elif icon_name == "bolt":
        c.rect(5, 1, 3, 3, C_GOLD)
        c.rect(3, 4, 6, 2, C_GOLD)
        c.rect(4, 6, 3, 3, C_GOLD)
        c.px(4, 9, C_GOLD_DARK)
        c.px(5, 2, C_CREAM)

    elif icon_name == "cat_mini":
        c.px(2, 2, C_OUTLINE)
        c.px(9, 2, C_OUTLINE)
        c.rect(2, 3, 8, 7, C_OUTLINE)
        c.rect(3, 4, 6, 5, C_CREAM)
        c.px(3, 3, C_FUR)
        c.px(8, 3, C_FUR)
        c.px(4, 6, C_EYE)
        c.px(7, 6, C_EYE)
        c.px(5, 7, C_BLUSH)
        c.px(6, 7, C_BLUSH)

    else:  # sparkle
        c.px(5, 1, C_GOLD)
        c.px(5, 2, C_GOLD)
        c.px(5, 9, C_GOLD)
        c.px(5, 10, C_GOLD)
        c.px(1, 5, C_GOLD)
        c.px(2, 5, C_GOLD)
        c.px(9, 5, C_GOLD)
        c.px(10, 5, C_GOLD)
        c.rect(4, 4, 3, 3, C_FUR_LIGHT)
        c.px(5, 5, C_CREAM)

    return c.to_pixmap(scale=scale)

