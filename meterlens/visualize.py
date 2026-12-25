"""Pillow-only charts + sample grid + CLI capture. Every number drawn
comes from the real evaluation run passed in by the CLI."""
from __future__ import annotations

import random

from PIL import Image, ImageDraw, ImageFont

from .reader import read_meter
from .render import render_meter

_FONT_PATHS = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
               "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
BG, TEXT, MUTED = (18, 22, 30), (240, 244, 248), (180, 190, 200)
GREEN, BLUE, AMBER, RED, TEAL = ((74, 222, 128), (56, 189, 248),
                                 (251, 191, 36), (248, 113, 113),
                                 (45, 212, 191))


def font(size: int):
    for path in _FONT_PATHS:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _canvas(w=920, h=560, title=""):
    img = Image.new("RGB", (w, h), BG)
    d = ImageDraw.Draw(img)
    d.text((24, 16), title, fill=TEXT, font=font(19))
    return img, d


def accuracy_chart(conditions: dict):
    """Exact-read accuracy on accepted photos + coverage, per condition."""
    img, d = _canvas(title="Exact-read accuracy on accepted photos "
                           "(synthetic meters)")
    rows = [(n, c) for n, c in conditions.items()
            if c["exact_accuracy_accepted_pct"] is not None]
    for i, (name, c) in enumerate(rows):
        y = 70 + i * 68
        acc = c["exact_accuracy_accepted_pct"]
        d.text((40, y), name, fill=TEXT, font=font(16))
        d.rectangle([270, y, 270 + acc / 100 * 380, y + 24], fill=GREEN)
        d.text((660, y), f"{acc:.1f}% exact", fill=GREEN, font=font(16))
        d.text((270, y + 30),
               f"accepted {c['accepted']}/{c['images']} "
               f"(coverage {c['coverage_pct']:.0f}%)  digit accuracy "
               f"{c['digit_accuracy_accepted_pct']:.1f}%",
               fill=MUTED, font=font(14))
    d.text((40, 522), "severe conditions are rejected for retake, never "
                      "guessed - see QC chart", fill=MUTED, font=font(14))
    return img


def qc_chart(conditions: dict, qc: dict):
    """Reject rate per condition: severe caught, readable kept."""
    img, d = _canvas(title="QC retake gate: unreadable caught, "
                           "readable kept (synthetic)")
    names = list(conditions)
    for i, name in enumerate(names):
        c = conditions[name]
        y = 62 + i * 46
        rate = 100 * c["rejected"] / c["images"]
        colour = RED if name.endswith("_severe") else TEAL
        d.text((40, y), name, fill=TEXT, font=font(15))
        d.rectangle([300, y, 300 + rate / 100 * 340, y + 20], fill=colour)
        d.text((652, y), f"{rate:.0f}% retake", fill=colour, font=font(15))
    d.text((40, 522),
           f"unreadable-reject precision {qc['precision']:.3f}  recall "
           f"{qc['recall']:.3f}  (tp {qc['tp']} fp {qc['fp']} fn {qc['fn']})",
           fill=MUTED, font=font(14))
    return img


def anomaly_chart(by_kind: dict, det: dict):
    """Anomaly flags by seeded case kind (rollover must stay unflagged)."""
    img, d = _canvas(title="Billing anomaly check by case kind "
                           "(seeded histories)")
    order = ["normal", "rollover", "spike", "drop", "reverse"]
    for i, kind in enumerate(order):
        row = by_kind.get(kind, {"cases": 0, "flagged": 0})
        y = 80 + i * 82
        rate = 100 * row["flagged"] / row["cases"] if row["cases"] else 0
        colour = GREEN if kind in ("normal", "rollover") else AMBER
        d.text((40, y), kind, fill=TEXT, font=font(17))
        d.rectangle([220, y, 220 + rate / 100 * 400, y + 26], fill=colour)
        d.text((632, y), f"flagged {row['flagged']}/{row['cases']}",
               fill=colour, font=font(16))
    d.text((40, 522),
           f"anomaly precision {det['precision']:.3f}  recall "
           f"{det['recall']:.3f}  (tp {det['tp']} fp {det['fp']} "
           f"fn {det['fn']})", fill=MUTED, font=font(14))
    return img


def sample_grid():
    """One synthetic sample per headline condition with its verdict."""
    rng = random.Random(99)
    samples = [("clean", "048213"), ("tilt_offset", "512907"),
               ("blur_severe", "331480"), ("glare_severe", "729154"),
               ("low_contrast_mild", "660218"),
               ("occlusion_severe", "184763")]
    img, d = _canvas(w=920, h=640,
                     title="Synthetic sample meters + verdicts "
                           "(verified or retake, never guessed)")
    for i, (condition, reading) in enumerate(samples):
        meter = render_meter(reading, condition, rng)
        verdict = read_meter(meter)
        thumb = meter.resize((280, 175))
        x, y = 30 + (i % 3) * 300, 60 + (i // 3) * 285
        img.paste(thumb, (x, y))
        label = (f"{condition}: VERIFIED {verdict['reading']}"
                 if verdict["status"] == "verified"
                 else f"{condition}: RETAKE")
        colour = GREEN if verdict["status"] == "verified" else RED
        d.text((x, y + 182), label, fill=colour, font=font(13))
        d.text((x, y + 204), f"true reading {reading}",
               fill=MUTED, font=font(13))
    return img


def cli_capture(lines: list[str]):
    img, d = _canvas(w=920, h=560, title="MeterLens AI - demo run")
    for i, line in enumerate(lines[:22]):
        d.text((32, 64 + i * 22), line, fill=TEXT, font=font(15))
    return img
