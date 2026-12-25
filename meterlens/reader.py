"""Meter reader: panel detection -> per-digit template matching -> verdict.

Each digit cell is binarized (dark pixels vs the cell median) and matched
against rendered 7-segment templates for 0-9 with a small translation
search (absorbs tilt/offset), scored by intersection-over-union. A photo
is only 'verified' when every QC gate passes AND every digit matches
confidently; otherwise the verdict is 'retake' with reasons -- the system
never guesses a billing reading.
"""
from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw

from .quality import assess_quality, find_panel
from .render import CELL_H, CELL_W, DIGITS, GAP, PANEL_H, PANEL_W, draw_digit

MIN_DIGIT_IOU = 0.60
_TEMPLATE_CACHE: dict = {}


def _templates(w: int, h: int) -> dict:
    if (w, h) not in _TEMPLATE_CACHE:
        out = {}
        for digit in "0123456789":
            im = Image.new("L", (CELL_W, CELL_H), 0)
            draw_digit(ImageDraw.Draw(im), 0, 0, digit, 255)
            resized = im.resize((w, h)) if (w, h) != (CELL_W, CELL_H) else im
            out[digit] = np.asarray(resized) > 0
        _TEMPLATE_CACHE[(w, h)] = out
    return _TEMPLATE_CACHE[(w, h)]


def _match_cell(dark: np.ndarray, w: int, h: int, pad: int):
    """Best (digit, IoU) over templates and small translations."""
    best_digit, best_iou = "?", -1.0
    for digit, tpl in _templates(w, h).items():
        tpl_area = int(tpl.sum())
        for dy in range(-pad, pad + 1, 2):
            for dx in range(-pad, pad + 1, 2):
                sub = dark[pad + dy:pad + dy + h, pad + dx:pad + dx + w]
                if sub.shape != tpl.shape:
                    continue
                inter = int((sub & tpl).sum())
                union = int(sub.sum()) + tpl_area - inter
                iou = inter / union if union else 0.0
                if iou > best_iou:
                    best_digit, best_iou = digit, iou
    return best_digit, best_iou


def read_meter(image: Image.Image) -> dict:
    """Read one meter photo. Returns a verdict dict; reading is None
    unless status == 'verified'."""
    rgb = np.asarray(image.convert("RGB"))
    box = find_panel(rgb)
    if box is None:
        return {"status": "retake", "reading": None, "digits": [],
                "digit_scores": [], "qc": None,
                "retake_reasons": ["meter display not found - "
                                   "frame the whole display and retake"]}
    qc = assess_quality(rgb, box)
    x0, y0, x1, y1 = box
    pw, ph = x1 - x0 + 1, y1 - y0 + 1
    gray = rgb.astype(float).mean(axis=2)
    # Binarize against the panel background level, not the cell median:
    # a fat digit (8) can cover most of its cell and flip the median.
    dark_threshold = np.median(gray[y0:y1 + 1, x0:x1 + 1]) - 28
    pad = 8
    digits, scores = [], []
    for i in range(DIGITS):
        cx = int(x0 + (24 + i * (CELL_W + GAP)) / PANEL_W * pw)
        cy = int(y0 + 36 / PANEL_H * ph)
        w = max(8, int(CELL_W / PANEL_W * pw))
        h = max(8, int(CELL_H / PANEL_H * ph))
        cell = gray[max(0, cy - pad):cy + h + pad,
                    max(0, cx - pad):cx + w + pad]
        if cell.shape[0] < h + 2 * pad or cell.shape[1] < w + 2 * pad:
            cell = np.pad(cell, ((0, h + 2 * pad - cell.shape[0]),
                                 (0, w + 2 * pad - cell.shape[1])),
                          mode="edge")
        dark = cell < dark_threshold
        digit, iou = _match_cell(dark, w, h, pad)
        digits.append(digit)
        scores.append(round(float(iou), 3))
    reasons = list(qc["retake_reasons"])
    if min(scores) < MIN_DIGIT_IOU:
        reasons.append("one or more digits unclear - retake straight-on, "
                       "closer, with nothing covering the display")
    verified = not reasons
    return {
        "status": "verified" if verified else "retake",
        "reading": "".join(digits) if verified else None,
        "digits": digits,
        "digit_scores": scores,
        "qc": {k: v for k, v in qc.items() if k != "retake_reasons"},
        "retake_reasons": reasons,
    }
