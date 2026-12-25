"""Image-quality QC gates: reject unreadable meter photos with a retake
reason instead of guessing a reading.

Gates (measured inside the detected LCD panel region):
- blur:     Laplacian variance below threshold  -> photo too blurry
- glare:    saturated-pixel ratio above threshold -> glare on display
- contrast: histogram spread (p95-p5) below threshold -> digits washed out
Thresholds were set with wide margins from the seeded synthetic set's
mild-vs-severe distributions (see RESEARCH.md); they are starting points
to re-calibrate on real photos, not universal constants.
"""
from __future__ import annotations

import numpy as np

BLUR_MIN_LAPLACIAN_VAR = 12.0
GLARE_MAX_SATURATED_RATIO = 0.06
CONTRAST_MIN_SPREAD = 40.0


def panel_mask(rgb: np.ndarray) -> np.ndarray:
    """LCD panel pixels: greenish mid-brightness, distinct from frame/bg."""
    r = rgb[..., 0].astype(int)
    g = rgb[..., 1].astype(int)
    b = rgb[..., 2].astype(int)
    return ((g - r) >= 4) & ((g - b) >= 10) & (g > 140) & (g < 235)


def find_panel(rgb: np.ndarray):
    """Locate the LCD panel bounding box via row/column density, which
    survives corner glare and partial occlusion better than raw extents.
    Returns (x0, y0, x1, y1) or None."""
    mask = panel_mask(rgb)
    if mask.sum() < 500:
        return None
    col = mask.sum(axis=0)
    row = mask.sum(axis=1)
    xs = np.where(col > 0.25 * col.max())[0]
    ys = np.where(row > 0.25 * row.max())[0]
    if len(xs) == 0 or len(ys) == 0:
        return None
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())


def assess_quality(rgb: np.ndarray, box) -> dict:
    """Compute QC metrics inside the panel and list retake reasons."""
    x0, y0, x1, y1 = box
    gray = rgb[y0:y1 + 1, x0:x1 + 1].astype(float).mean(axis=2)
    lap = (-4 * gray[1:-1, 1:-1] + gray[:-2, 1:-1] + gray[2:, 1:-1]
           + gray[1:-1, :-2] + gray[1:-1, 2:])
    lap_var = float(np.var(lap))
    saturated = float((gray > 248).mean())
    p5, p95 = np.percentile(gray, [5, 95])
    spread = float(p95 - p5)
    reasons = []
    if lap_var < BLUR_MIN_LAPLACIAN_VAR:
        reasons.append("photo too blurry - hold steady and retake closer")
    if saturated > GLARE_MAX_SATURATED_RATIO:
        reasons.append("glare on the display - change angle and retake")
    if spread < CONTRAST_MIN_SPREAD:
        reasons.append("digits washed out - improve light and retake")
    return {
        "laplacian_var": round(lap_var, 2),
        "saturated_ratio": round(saturated, 4),
        "contrast_spread": round(spread, 1),
        "retake_reasons": reasons,
    }
