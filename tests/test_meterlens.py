"""Reader / renderer / QC tests on seeded synthetic meters."""
import random

import numpy as np
from PIL import Image

from meterlens.dataset import consumption_cases, meter_dataset
from meterlens.quality import assess_quality, find_panel
from meterlens.reader import read_meter
from meterlens.render import CONDITIONS, UNREADABLE, render_meter
from meterlens.visualize import (accuracy_chart, anomaly_chart,
                                 cli_capture, qc_chart, sample_grid)


def _read(reading, condition, seed=5):
    return read_meter(render_meter(reading, condition, random.Random(seed)))


def test_clean_reading_verified_exact():
    v = _read("048213", "clean")
    assert v["status"] == "verified" and v["reading"] == "048213"


def test_clean_all_same_digit():
    assert _read("888888", "clean")["reading"] == "888888"


def test_clean_leading_zeros_kept():
    assert _read("000123", "clean")["reading"] == "000123"


def test_tilt_offset_still_verified():
    v = _read("512907", "tilt_offset", seed=9)
    assert v["status"] == "verified" and v["reading"] == "512907"


def test_blur_mild_verified():
    assert _read("331480", "blur_mild")["status"] == "verified"


def test_glare_mild_verified():
    assert _read("729154", "glare_mild")["status"] == "verified"


def test_low_contrast_mild_verified():
    assert _read("660218", "low_contrast_mild")["status"] == "verified"


def test_occlusion_mild_verified():
    assert _read("184763", "occlusion_mild")["status"] == "verified"


def test_blur_severe_retake_with_reason():
    v = _read("331480", "blur_severe")
    assert v["status"] == "retake" and v["reading"] is None
    assert any("blurry" in r for r in v["retake_reasons"])


def test_glare_severe_retake_with_reason():
    v = _read("729154", "glare_severe")
    assert v["status"] == "retake" and v["reading"] is None
    assert any("glare" in r for r in v["retake_reasons"])


def test_low_contrast_severe_retake():
    v = _read("660218", "low_contrast_severe")
    assert v["status"] == "retake" and v["reading"] is None
    assert v["retake_reasons"]


def test_occlusion_severe_retake():
    v = _read("184763", "occlusion_severe")
    assert v["status"] == "retake" and v["reading"] is None


def test_retake_never_returns_a_reading():
    for cond in UNREADABLE:
        assert _read("123456", cond)["reading"] is None


def test_digit_scores_reported_per_digit():
    v = _read("048213", "clean")
    assert len(v["digit_scores"]) == 6
    assert all(0.6 <= s <= 1.0 for s in v["digit_scores"])


def test_qc_metrics_reported():
    v = _read("048213", "clean")
    assert set(v["qc"]) == {"laplacian_var", "saturated_ratio",
                            "contrast_spread"}


def test_blank_image_retake_not_crash():
    v = read_meter(Image.new("RGB", (640, 400), (200, 200, 200)))
    assert v["status"] == "retake" and v["reading"] is None


def test_render_rejects_bad_reading():
    try:
        render_meter("12345", "clean")
        raise AssertionError("expected ValueError")
    except ValueError:
        pass


def test_render_rejects_unknown_condition():
    try:
        render_meter("123456", "underwater")
        raise AssertionError("expected ValueError")
    except ValueError:
        pass


def test_render_deterministic_with_seed():
    a = render_meter("048213", "tilt_offset", random.Random(3))
    b = render_meter("048213", "tilt_offset", random.Random(3))
    assert np.array_equal(np.asarray(a), np.asarray(b))


def test_panel_found_on_clean():
    img = render_meter("048213", "clean", random.Random(1))
    box = find_panel(np.asarray(img))
    assert box is not None and box[2] - box[0] > 300


def test_quality_gate_flags_severe_blur():
    img = render_meter("048213", "blur_severe", random.Random(1))
    rgb = np.asarray(img)
    qc = assess_quality(rgb, find_panel(rgb))
    assert qc["laplacian_var"] < 12.0 and qc["retake_reasons"]


def test_dataset_size_and_labels():
    items = meter_dataset(per_condition=3)
    assert len(items) == 3 * len(CONDITIONS)
    assert sum(i["unreadable"] for i in items) == 3 * len(UNREADABLE)
    assert all(len(i["reading"]) == 6 for i in items)


def test_consumption_cases_labels():
    cases = consumption_cases()
    assert len(cases) == 120
    kinds = {c["kind"] for c in cases}
    assert kinds == {"normal", "spike", "drop", "reverse", "rollover"}
    assert all(c["anomaly_label"] == (c["kind"] in
                                      ("spike", "drop", "reverse"))
               for c in cases)


def test_charts_render():
    conds = {"clean": {"images": 24, "accepted": 24, "rejected": 0,
                       "coverage_pct": 100.0,
                       "exact_accuracy_accepted_pct": 100.0,
                       "digit_accuracy_accepted_pct": 100.0}}
    qc = {"precision": 0.97, "recall": 1.0, "tp": 96, "fp": 3, "fn": 0}
    assert accuracy_chart(conds).size == (920, 560)
    assert qc_chart(conds, qc).size == (920, 560)
    kinds = {"normal": {"cases": 72, "flagged": 0}}
    assert anomaly_chart(kinds, qc).size == (920, 560)
    assert cli_capture(["line"]).size == (920, 560)


def test_sample_grid_renders():
    assert sample_grid().size == (920, 640)
