"""Evaluation harness: reading accuracy per condition, QC reject
precision/recall on unreadable photos, anomaly precision/recall on
seeded histories, and per-image latency. All data synthetic + seeded.
Success framing: verified reads, caught unreadable photos, caught
billing anomalies -- never a guessed reading."""
from __future__ import annotations

import time
from collections import defaultdict

from .billing import check_reading
from .dataset import consumption_cases, meter_dataset
from .reader import read_meter


def _pr(tp: int, fp: int, fn: int) -> dict:
    return {
        "tp": tp, "fp": fp, "fn": fn,
        "precision": round(tp / (tp + fp), 4) if tp + fp else 0.0,
        "recall": round(tp / (tp + fn), 4) if tp + fn else 0.0,
    }


def evaluate(per_condition: int = 24) -> dict:
    items = meter_dataset(per_condition=per_condition)
    per_cond: dict = defaultdict(lambda: {
        "images": 0, "accepted": 0, "exact_accepted": 0,
        "digit_correct": 0, "digit_total": 0, "rejected": 0})
    qc_tp = qc_fp = qc_fn = 0
    start = time.perf_counter()
    for item in items:
        verdict = read_meter(item["image"])
        row = per_cond[item["condition"]]
        row["images"] += 1
        rejected = verdict["status"] == "retake"
        if rejected:
            row["rejected"] += 1
        else:
            row["accepted"] += 1
            row["exact_accepted"] += verdict["reading"] == item["reading"]
            row["digit_correct"] += sum(
                a == b for a, b in zip(verdict["reading"], item["reading"]))
            row["digit_total"] += len(item["reading"])
        if rejected and item["unreadable"]:
            qc_tp += 1
        elif rejected:
            qc_fp += 1
        elif item["unreadable"]:
            qc_fn += 1
    elapsed_ms = (time.perf_counter() - start) * 1000

    conditions = {}
    for name, row in sorted(per_cond.items()):
        conditions[name] = {
            **row,
            "coverage_pct": round(100 * row["accepted"] / row["images"], 1),
            "exact_accuracy_accepted_pct": (
                round(100 * row["exact_accepted"] / row["accepted"], 1)
                if row["accepted"] else None),
            "digit_accuracy_accepted_pct": (
                round(100 * row["digit_correct"] / row["digit_total"], 2)
                if row["digit_total"] else None),
        }
    readable = [c for n, c in conditions.items()
                if not n.endswith("_severe")]
    accepted = sum(c["accepted"] for c in conditions.values())
    exact = sum(c["exact_accepted"] for c in conditions.values())

    cases = consumption_cases()
    a_tp = a_fp = a_fn = 0
    by_kind: dict = defaultdict(lambda: {"cases": 0, "flagged": 0})
    for case in cases:
        result = check_reading(case["previous"], case["current"],
                               case["history"])
        by_kind[case["kind"]]["cases"] += 1
        by_kind[case["kind"]]["flagged"] += bool(result["anomaly"])
        if result["anomaly"] and case["anomaly_label"]:
            a_tp += 1
        elif result["anomaly"]:
            a_fp += 1
        elif case["anomaly_label"]:
            a_fn += 1

    return {
        "project": "MeterLens AI",
        "data": "SYNTHETIC seeded meter images + consumption histories "
                "(no real meter photo, no real household); PKR slabs are "
                "a stated assumption, not an official tariff",
        "seed": 20261225,
        "images": len(items),
        "conditions": conditions,
        "headline": {
            "readable_images": sum(c["images"] for c in readable),
            "unreadable_images": len(items)
            - sum(c["images"] for c in readable),
            "accepted": accepted,
            "exact_reads": exact,
            "exact_accuracy_on_accepted_pct":
                round(100 * exact / accepted, 1) if accepted else None,
            "guessed_readings_on_unreadable": qc_fn,
            "ms_per_image": round(elapsed_ms / len(items), 1),
        },
        "qc_reject_unreadable": _pr(qc_tp, qc_fp, qc_fn),
        "anomaly_cases": len(cases),
        "anomaly_detection": _pr(a_tp, a_fp, a_fn),
        "anomaly_by_kind": dict(sorted(by_kind.items())),
    }
