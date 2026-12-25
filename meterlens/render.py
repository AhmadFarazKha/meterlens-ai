"""Synthetic electricity-meter display renderer (seeded, honest).

Draws a 6-digit 7-segment-style LCD meter panel with PIL and applies
seeded photo conditions: clean, blur, glare, low contrast, tilt/offset
and partial occlusion, each in mild (readable) and severe (unreadable
by construction) variants. This is SYNTHETIC data: no real meter photo
is used anywhere in this project. Per-sample jitter (panel/digit shade,
panel scale, segment thickness) keeps samples from being pixel-identical
clones, but the renderer and the reader's templates share the same
7-segment geometry -- see README limitations.
"""
from __future__ import annotations

import random

from PIL import Image, ImageDraw, ImageFilter

SEGMENTS = {
    "0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc",
    "5": "afgcd", "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abcdfg",
}
CELL_W, CELL_H, GAP, DIGITS = 64, 104, 14, 6
PANEL_W = DIGITS * CELL_W + (DIGITS - 1) * GAP + 48
PANEL_H = CELL_H + 64
IMG_W, IMG_H = 640, 400

CONDITIONS = [
    "clean", "tilt_offset",
    "blur_mild", "blur_severe",
    "glare_mild", "glare_severe",
    "low_contrast_mild", "low_contrast_severe",
    "occlusion_mild", "occlusion_severe",
]
# Severe variants are unreadable by construction: a correct system must
# ask for a retake instead of guessing a reading.
UNREADABLE = {c for c in CONDITIONS if c.endswith("_severe")}


def _segment_rects(w: int, h: int, t: int) -> dict:
    return {
        "a": (2, 0, w - 4, t), "g": (2, h // 2 - t // 2, w - 4, t),
        "d": (2, h - t, w - 4, t),
        "f": (0, 2, t, h // 2 - 4), "b": (w - t, 2, t, h // 2 - 4),
        "e": (0, h // 2 + 2, t, h // 2 - 4),
        "c": (w - t, h // 2 + 2, t, h // 2 - 4),
    }


def draw_digit(draw: ImageDraw.ImageDraw, x: int, y: int, digit: str,
               color, w: int = CELL_W, h: int = CELL_H, t: int = 13) -> None:
    for seg in SEGMENTS[digit]:
        rx, ry, rw, rh = _segment_rects(w, h, t)[seg]
        draw.rectangle([x + rx, y + ry, x + rx + rw, y + ry + rh], fill=color)


def render_meter(reading: str, condition: str = "clean",
                 rng: random.Random | None = None) -> Image.Image:
    """Render one synthetic meter photo for a 6-digit reading string."""
    if len(reading) != DIGITS or not reading.isdigit():
        raise ValueError(f"reading must be {DIGITS} digits, got {reading!r}")
    if condition not in CONDITIONS:
        raise ValueError(f"unknown condition {condition!r}")
    rng = rng or random.Random(0)
    scale = rng.uniform(0.94, 1.05)
    thick = rng.choice([11, 12, 13, 13, 14, 15])
    delta = rng.randint(-6, 6)
    panel = tuple(c + delta + rng.randint(-2, 2) for c in (196, 205, 188))
    bg_delta = rng.randint(-14, 14)
    bg = tuple(c + bg_delta for c in (120, 118, 112))
    frame = (60, 62, 66)
    pw, ph = int(PANEL_W * scale), int(PANEL_H * scale)
    cw, ch, gap = int(CELL_W * scale), int(CELL_H * scale), int(GAP * scale)
    ox, oy = (IMG_W - pw) // 2, (IMG_H - ph) // 2
    if condition == "tilt_offset":
        ox += rng.randint(-28, 28)
        oy += rng.randint(-18, 18)

    if condition == "low_contrast_mild":
        digit_color = tuple(c - 78 for c in panel)
    elif condition == "low_contrast_severe":
        digit_color = tuple(c - 25 for c in panel)
    else:
        shade = rng.randint(22, 40)
        digit_color = (shade, shade + 4, shade + 2)

    img = Image.new("RGB", (IMG_W, IMG_H), bg)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([ox - 26, oy - 26, ox + pw + 26, oy + ph + 26],
                        18, fill=frame)
    d.rectangle([ox, oy, ox + pw, oy + ph], fill=panel)
    d.text((ox + 14, oy + 8), "kWh", fill=(70, 80, 70))
    for i, ch_digit in enumerate(reading):
        draw_digit(d, ox + int(24 * scale) + i * (cw + gap)
                   + rng.randint(-2, 2),
                   oy + int(36 * scale) + rng.randint(-2, 2),
                   ch_digit, digit_color,
                   w=cw, h=ch, t=max(9, int(thick * scale)))

    if condition == "tilt_offset":
        img = img.rotate(rng.uniform(-2.2, 2.2),
                         resample=Image.BILINEAR, fillcolor=bg)
    elif condition == "blur_mild":
        img = img.filter(ImageFilter.GaussianBlur(1.6))
    elif condition == "blur_severe":
        img = img.filter(ImageFilter.GaussianBlur(6.0))
    elif condition in ("glare_mild", "glare_severe"):
        overlay = Image.new("L", (IMG_W, IMG_H), 0)
        od = ImageDraw.Draw(overlay)
        if condition == "glare_mild":      # corner glare, digits intact
            od.ellipse([520, -50, 690, 105], fill=170)
        else:                              # glare washes out the digits
            od.ellipse([90, 60, 560, 360], fill=255)
        overlay = overlay.filter(ImageFilter.GaussianBlur(28))
        img = Image.composite(Image.new("RGB", (IMG_W, IMG_H),
                                        (255, 255, 252)), img, overlay)
    elif condition in ("occlusion_mild", "occlusion_severe"):
        d = ImageDraw.Draw(img)
        if condition == "occlusion_mild":  # object at frame edge only
            d.rectangle([0, 330, 150, 400], fill=(90, 70, 50))
        else:                              # object covers middle digits
            d.rectangle([150, 120, 470, 300], fill=(90, 70, 50))
    return img
