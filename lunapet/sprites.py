"""Programmatic kawaii pixel-art sprite generator for LunaPet.

Generates crisp 32x32 pixel-art frames scaled with nearest-neighbor filtering
for every animation state, direction, and unlockable accessory — zero external
image assets required.
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QIcon, QImage, QPixmap, QTransform

from lunapet.constants import (
    ALL_STATES,
    SPRITE_LOGICAL_SIZE,
    SPRITE_SCALE,
    STATE_EATING,
    STATE_HAPPY,
    STATE_IDLE,
    STATE_PLAYING,
    STATE_SAD,
    STATE_SLEEPING,
    STATE_WALKING,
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
C_FISH = QColor("#B8A1E3")
C_BOWL = QColor("#9575CD")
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


def _draw_shadow(c: PixelCanvas, y: int = 29, width: int = 16) -> None:
    x0 = (32 - width) // 2
    c.hline(x0 + 1, x0 + width - 2, y, C_SHADOW)
    c.hline(x0, x0 + width - 1, y + 1, C_SHADOW)


def _draw_tail(c: PixelCanvas, wag_phase: int, dy: int = 0) -> None:
    """Draw a curled pastel tail on the left side of the cat."""
    base_y = 24 + dy
    if wag_phase == 0:
        pts = [(8, base_y), (7, base_y - 1), (6, base_y - 2), (6, base_y - 4), (7, base_y - 5)]
    elif wag_phase == 1:
        pts = [(8, base_y), (7, base_y - 1), (6, base_y - 3), (7, base_y - 5), (8, base_y - 6)]
    elif wag_phase == 2:
        pts = [(8, base_y), (7, base_y - 1), (5, base_y - 2), (5, base_y - 4), (6, base_y - 5)]
    else:
        pts = [(8, base_y), (7, base_y - 1), (6, base_y - 2), (7, base_y - 4), (8, base_y - 5)]

    # Draw connected segments so the curl stays solid throughout the wag.
    trail = [pts[0]]
    for tx, ty in pts[1:]:
        last_x, last_y = trail[-1]
        if abs(ty - last_y) == 2:
            trail.append((last_x, (last_y + ty) // 2))
        trail.append((tx, ty))
    for tx, ty in pts:
        c.rect(tx - 1, ty - 1, 4, 3, C_OUTLINE)
    for idx, (tx, ty) in enumerate(trail):
        # Cute white-and-lavender striped tail matching Luna for Fakiah
        c.hline(tx, tx + 1, ty, C_CREAM if idx % 2 == 0 else C_FUR)
    tip_x, tip_y = pts[-1]
    c.hline(tip_x, tip_x + 1, tip_y, C_ACCENT)


def _draw_standing_cat_body(
    c: PixelCanvas,
    head_dy: int = 0,
    body_dy: int = 0,
    walk_frame: int | None = None,
    droopy_ears: bool = False,
) -> tuple[int, int]:
    """Draw the main kawaii cat silhouette (ears, head, plump body, paws).

    Returns (head_x, head_y) top-left anchor of the head for face & accessories.
    """
    hx = 9
    hy = 8 + head_dy
    by = 19 + body_dy

    # --- Body ---
    # Outline
    c.hline(11, 21, by, C_OUTLINE)
    c.rect(10, by + 1, 13, 7, C_OUTLINE)
    c.hline(11, 21, by + 8, C_OUTLINE)
    # Fur fill (creamy white body with soft lavender back patch)
    c.rect(11, by + 1, 11, 7, C_CREAM)
    c.rect(11, by + 1, 4, 4, C_FUR)
    c.rect(12, by + 1, 2, 2, C_FUR_LIGHT)
    c.rect(14, by + 3, 5, 4, C_BELLY)

    # Signature purple collar bow + tiny golden bell
    c.hline(12, 20, by + 1, C_ACCENT)
    c.rect(12, by + 1, 2, 2, C_ACCENT)
    c.rect(14, by + 1, 1, 2, C_FUR_LIGHT)
    c.px(16, by + 2, C_GOLD)
    c.px(16, by + 1, C_GOLD_DARK)

    # --- Paws ---
    if walk_frame is None:
        # Sitting / standing neat paws
        for px in (11, 19):
            c.rect(px, by + 7, 3, 2, C_OUTLINE)
            c.rect(px + 1, by + 7, 1, 1, C_CREAM)
        c.rect(12, by + 7, 2, 2, C_CREAM)
        c.rect(19, by + 7, 2, 2, C_CREAM)
        c.hline(11, 14, by + 9, C_OUTLINE)
        c.hline(18, 21, by + 9, C_OUTLINE)
    else:
        # Walking animated paws (4 frames)
        offsets = [
            (0, 1, 1, 0),
            (1, 0, 0, 1),
            (0, -1, 1, 0),
            (-1, 0, 0, -1),
        ][walk_frame % 4]
        p1x, p1y, p2x, p2y = 11 + offsets[0], by + 8 + offsets[1], 19 + offsets[2], by + 8 + offsets[3]
        for px, py in ((p1x, p1y), (p2x, p2y)):
            c.rect(px, py - 1, 3, 2, C_OUTLINE)
            c.px(px + 1, py - 1, C_CREAM)
            c.px(px + 1, py, C_FUR_LIGHT)

    # --- Head (round chibi head) ---
    c.hline(hx + 2, hx + 12, hy, C_OUTLINE)
    c.hline(hx + 1, hx + 13, hy + 1, C_OUTLINE)
    c.rect(hx, hy + 2, 15, 8, C_OUTLINE)
    c.hline(hx + 1, hx + 13, hy + 10, C_OUTLINE)
    c.hline(hx + 2, hx + 12, hy + 11, C_OUTLINE)

    # Head fur fill (creamy white face with pastel-purple ear/forehead patches)
    c.hline(hx + 2, hx + 12, hy + 1, C_FUR)
    c.rect(hx + 1, hy + 2, 13, 8, C_CREAM)
    c.hline(hx + 2, hx + 12, hy + 10, C_CREAM)
    c.rect(hx + 1, hy + 2, 4, 3, C_FUR)
    c.rect(hx + 10, hy + 2, 4, 3, C_FUR)
    c.hline(hx + 2, hx + 5, hy + 1, C_FUR_LIGHT)
    c.hline(hx + 9, hx + 12, hy + 1, C_FUR_LIGHT)
    c.px(hx + 3, hy + 2, C_ACCENT)
    c.px(hx + 11, hy + 2, C_ACCENT)
    c.px(hx + 7, hy + 1, C_FUR)

    # --- Ears ---
    if droopy_ears:
        # Left droopy ear
        c.rect(hx - 1, hy + 1, 3, 3, C_OUTLINE)
        c.px(hx, hy + 2, C_FUR)
        c.px(hx + 1, hy + 2, C_BELLY)
        # Right droopy ear
        c.rect(hx + 13, hy + 1, 3, 3, C_OUTLINE)
        c.px(hx + 14, hy + 2, C_FUR)
        c.px(hx + 13, hy + 2, C_BELLY)
    else:
        # Left perky triangular ear
        c.px(hx + 1, hy - 4, C_OUTLINE)
        c.hline(hx + 1, hx + 2, hy - 3, C_OUTLINE)
        c.hline(hx + 1, hx + 3, hy - 2, C_OUTLINE)
        c.hline(hx + 1, hx + 4, hy - 1, C_OUTLINE)
        c.px(hx + 2, hy - 2, C_FUR)
        c.px(hx + 2, hy - 1, C_BLUSH)
        c.px(hx + 3, hy - 1, C_FUR)

        # Right perky triangular ear
        c.px(hx + 13, hy - 4, C_OUTLINE)
        c.hline(hx + 12, hx + 13, hy - 3, C_OUTLINE)
        c.hline(hx + 11, hx + 13, hy - 2, C_OUTLINE)
        c.hline(hx + 10, hx + 13, hy - 1, C_OUTLINE)
        c.px(hx + 12, hy - 2, C_FUR)
        c.px(hx + 12, hy - 1, C_BLUSH)
        c.px(hx + 11, hy - 1, C_FUR)

    return hx, hy


def _draw_moon_mark(c: PixelCanvas, x: int, y: int) -> None:
    """Draw Luna's small cream crescent."""
    c.hline(x + 1, x + 2, y, C_CREAM)
    c.px(x, y + 1, C_CREAM)
    c.hline(x + 1, x + 2, y + 2, C_CREAM)


def _draw_face(
    c: PixelCanvas,
    hx: int,
    hy: int,
    expression: str = "normal",
) -> None:
    """Draw expressive kawaii eyes, rosy cheeks, nose, and mouth."""
    # Rosy cheeks
    c.rect(hx + 2, hy + 7, 2, 1, C_BLUSH)
    c.rect(hx + 11, hy + 7, 2, 1, C_BLUSH)
    c.hline(hx + 1, hx + 2, hy + 8, C_COAT_SHADE)
    c.hline(hx + 12, hx + 13, hy + 8, C_COAT_SHADE)

    # Nose
    c.px(hx + 7, hy + 7, C_NOSE)

    if expression == "normal":
        # Big shiny eyes
        for ex in (hx + 4, hx + 10):
            c.rect(ex, hy + 4, 2, 3, C_EYE)
            c.px(ex, hy + 5, C_CREAM)  # sparkle
        # Cute :3 mouth
        c.px(hx + 6, hy + 8, C_OUTLINE)
        c.px(hx + 8, hy + 8, C_OUTLINE)

    elif expression == "blink":
        # Closed happy blink lines
        c.hline(hx + 4, hx + 5, hy + 6, C_EYE)
        c.hline(hx + 10, hx + 11, hy + 6, C_EYE)
        c.px(hx + 6, hy + 8, C_OUTLINE)
        c.px(hx + 8, hy + 8, C_OUTLINE)

    elif expression == "happy":
        # Joyful ^ ^ eyes
        for ex in (hx + 4, hx + 10):
            c.px(ex, hy + 6, C_EYE)
            c.px(ex + 1, hy + 5, C_EYE)
            c.px(ex + 2, hy + 6, C_EYE)
        # Happy open smile
        c.px(hx + 6, hy + 8, C_OUTLINE)
        c.px(hx + 7, hy + 9, C_BLUSH)
        c.px(hx + 8, hy + 8, C_OUTLINE)

    elif expression == "eating_open":
        # Happy eyes + open nom mouth
        c.hline(hx + 4, hx + 5, hy + 5, C_EYE)
        c.hline(hx + 10, hx + 11, hy + 5, C_EYE)
        c.rect(hx + 6, hy + 8, 3, 2, C_BLUSH)
        c.px(hx + 7, hy + 8, C_NOSE)

    elif expression == "eating_closed":
        c.hline(hx + 4, hx + 5, hy + 6, C_EYE)
        c.hline(hx + 10, hx + 11, hy + 6, C_EYE)
        c.hline(hx + 6, hx + 8, hy + 8, C_OUTLINE)

    elif expression == "sad":
        # Teary big eyes
        for ex in (hx + 4, hx + 10):
            c.rect(ex, hy + 5, 2, 2, C_EYE)
            c.px(ex, hy + 5, C_CREAM)
            c.px(ex + 1, hy + 7, C_TEAR)
        # Little frown
        c.px(hx + 6, hy + 9, C_OUTLINE)
        c.px(hx + 7, hy + 8, C_OUTLINE)
        c.px(hx + 8, hy + 9, C_OUTLINE)


def _draw_sleeping_cat(c: PixelCanvas, frame: int) -> tuple[int, int]:
    """Draw a curled-up loaf/sleeping pastel cat."""
    breath = 1 if frame in (1, 2) else 0
    by = 18 + breath

    _draw_shadow(c, y=29, width=20)

    # Curled loaf body
    c.hline(8, 23, by, C_OUTLINE)
    c.hline(7, 24, by + 1, C_OUTLINE)
    c.rect(6, by + 2, 20, 7, C_OUTLINE)
    c.hline(7, 24, by + 9, C_OUTLINE)

    c.hline(8, 23, by + 1, C_COAT_LIGHT)
    c.rect(7, by + 2, 18, 7, C_COAT_SHADE)
    c.rect(9, by + 4, 8, 4, C_BELLY)
    # Curled tail tucked in front
    c.hline(8, 14, by + 8, C_COAT_LIGHT)
    c.hline(13, 15, by + 8, C_CREAM)

    # Head tucked on right
    hx = 13
    hy = by - 3
    c.hline(hx + 1, hx + 10, hy, C_OUTLINE)
    c.rect(hx, hy + 1, 12, 8, C_OUTLINE)
    c.hline(hx + 1, hx + 10, hy + 9, C_OUTLINE)
    c.rect(hx + 1, hy + 1, 10, 8, C_COAT)
    c.hline(hx + 2, hx + 9, hy + 1, C_COAT_LIGHT)
    c.rect(hx + 3, hy + 6, 6, 2, C_CREAM)
    _draw_moon_mark(c, hx + 5, hy + 1)

    # Ears
    c.px(hx + 2, hy - 2, C_OUTLINE)
    c.hline(hx + 1, hx + 3, hy - 1, C_OUTLINE)
    c.px(hx + 2, hy - 1, C_BLUSH)

    c.px(hx + 9, hy - 2, C_OUTLINE)
    c.hline(hx + 8, hx + 10, hy - 1, C_OUTLINE)
    c.px(hx + 9, hy - 1, C_BLUSH)

    # Peaceful sleeping eyes & cheeks
    c.hline(hx + 2, hx + 4, hy + 5, C_EYE)
    c.hline(hx + 7, hx + 9, hy + 5, C_EYE)
    c.px(hx + 2, hy + 6, C_BLUSH)
    c.px(hx + 9, hy + 6, C_BLUSH)
    c.px(hx + 6, hy + 6, C_NOSE)

    # Animated floating Zzz
    if frame == 0:
        _draw_z(c, 24, 11, small=True)
    elif frame == 1:
        _draw_z(c, 25, 9, small=True)
        _draw_z(c, 22, 13, small=True)
    elif frame == 2:
        _draw_z(c, 26, 7, small=False)
        _draw_z(c, 23, 12, small=True)
    else:
        _draw_z(c, 26, 6, small=False)

    return hx - 1, hy


def _draw_accessory(c: PixelCanvas, accessory: str, hx: int, hy: int) -> None:
    """Render an unlockable pixel-art accessory anchored to the cat's head."""
    if accessory == "none":
        return

    if accessory == "ribbon":
        # Sweet pink-lavender bow near right ear
        rx, ry = hx + 9, hy - 2
        c.rect(rx, ry, 2, 2, C_RIBBON)
        c.rect(rx + 3, ry, 2, 2, C_RIBBON)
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


def _draw_food_bowl(c: PixelCanvas, frame: int) -> None:
    """Draw a cute little pastel food bowl with munching crumbs."""
    bx, by = 22, 25
    c.hline(bx, bx + 6, by, C_OUTLINE)
    c.rect(bx, by + 1, 7, 3, C_BOWL)
    c.hline(bx + 1, bx + 5, by + 4, C_OUTLINE)
    c.hline(bx + 1, bx + 5, by + 1, C_FISH)
    # Animated floating nibble crumbs
    if frame % 2 == 0:
        c.px(bx + 2, by - 2, C_GOLD)
        c.px(bx + 4, by - 3, C_BLUSH)
    else:
        c.px(bx + 1, by - 3, C_GOLD)
        c.px(bx + 5, by - 2, C_BLUSH)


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


def render_frame(
    state: str,
    frame: int,
    accessory: str = "none",
    facing_left: bool = False,
    scale: int = SPRITE_SCALE,
) -> QPixmap:
    """Render a single animated pixel-art frame for the given state & accessory."""
    c = PixelCanvas(SPRITE_LOGICAL_SIZE)
    f = frame % 4

    if state == STATE_SLEEPING:
        hx, hy = _draw_sleeping_cat(c, f)
        _draw_accessory(c, accessory, hx, hy)
        return c.to_pixmap(scale=scale, flip_x=facing_left)

    _draw_shadow(c)

    if state == STATE_IDLE:
        bob = 1 if f in (1, 2) else 0
        _draw_tail(c, f, dy=bob)
        hx, hy = _draw_standing_cat_body(c, head_dy=bob, body_dy=0)
        expr = "blink" if f == 3 else "normal"
        _draw_face(c, hx, hy, expr)
        _draw_accessory(c, accessory, hx, hy)

    elif state == STATE_WALKING:
        bob = -1 if f in (1, 3) else 0
        _draw_tail(c, f, dy=bob)
        hx, hy = _draw_standing_cat_body(c, head_dy=bob, body_dy=bob, walk_frame=f)
        _draw_face(c, hx, hy, "normal")
        _draw_accessory(c, accessory, hx, hy)

    elif state == STATE_EATING:
        bob = 1 if f % 2 == 1 else 0
        _draw_tail(c, f, dy=0)
        hx, hy = _draw_standing_cat_body(c, head_dy=bob + 1, body_dy=0)
        expr = "eating_open" if f % 2 == 0 else "eating_closed"
        _draw_face(c, hx, hy, expr)
        _draw_accessory(c, accessory, hx, hy)
        _draw_food_bowl(c, f)

    elif state == STATE_HAPPY:
        jump = -2 if f in (1, 3) else 0
        _draw_tail(c, f, dy=jump)
        hx, hy = _draw_standing_cat_body(c, head_dy=jump, body_dy=jump)
        _draw_face(c, hx, hy, "happy")
        _draw_accessory(c, accessory, hx, hy)
        # Floating pastel hearts & sparkles
        if f in (0, 2):
            _draw_heart(c, 2, 4)
            _draw_sparkle(c, 26, 6)
        else:
            _draw_heart(c, 2, 2)
            _draw_sparkle(c, 25, 4)

    elif state == STATE_PLAYING:
        hop = -1 if f in (1, 3) else 0
        _draw_tail(c, f, dy=hop)
        hx, hy = _draw_standing_cat_body(c, head_dy=hop, body_dy=hop)
        _draw_face(c, hx, hy, "happy")
        _draw_accessory(c, accessory, hx, hy)
        _draw_yarn_ball(c, f)
        if f in (0, 2):
            _draw_sparkle(c, 3, 6)

    elif state == STATE_SAD:
        bob = 1 if f in (1, 2) else 0
        _draw_tail(c, 0, dy=1)
        hx, hy = _draw_standing_cat_body(c, head_dy=bob + 1, body_dy=0, droopy_ears=True)
        _draw_face(c, hx, hy, "sad")
        _draw_accessory(c, accessory, hx, hy)
        # Falling teardrop animation
        if f in (1, 2):
            c.px(hx + 5, hy + 8 + (f - 1), C_TEAR)
            c.px(hx + 11, hy + 8 + (f - 1), C_TEAR)

    else:
        _draw_tail(c, f)
        hx, hy = _draw_standing_cat_body(c)
        _draw_face(c, hx, hy, "normal")
        _draw_accessory(c, accessory, hx, hy)

    return c.to_pixmap(scale=scale, flip_x=facing_left)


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

