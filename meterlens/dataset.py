"""Seeded synthetic evaluation data: meter photos + consumption histories.

Everything here is generated with fixed seeds -- no real meter photo, no
real household. Labels (unreadable / anomaly) are known by construction.
"""
from __future__ import annotations

import random

from .render import CONDITIONS, UNREADABLE, render_meter

SEED = 20261225


def meter_dataset(per_condition: int = 24, seed: int = SEED) -> list[dict]:
    """240 images by default: 10 conditions x 24, each with ground truth."""
    rng = random.Random(seed)
    items = []
    for condition in CONDITIONS:
        for _ in range(per_condition):
            reading = "".join(rng.choice("0123456789") for _ in range(6))
            items.append({
                "reading": reading,
                "condition": condition,
                "unreadable": condition in UNREADABLE,
                "image": render_meter(reading, condition, rng),
            })
    return items


def consumption_cases(n_households: int = 60, seed: int = SEED) -> list[dict]:
    """Seeded household histories with labeled injected anomalies.

    Each case: previous/current readings + 6 months of history units.
    Anomaly labels: spike, drop, reverse. Rollover months are labeled
    normal -- a correct checker verifies them instead of flagging.
    """
    rng = random.Random(seed + 1)
    cases = []
    kinds = (["normal"] * 5 + ["spike", "drop", "reverse", "rollover",
                               "normal"])
    for i in range(n_households * 2):
        base = rng.randint(90, 480)               # normal units/month
        history = [max(20, int(base * rng.uniform(0.8, 1.25)))
                   for _ in range(6)]
        kind = kinds[i % len(kinds)]
        previous = rng.randint(100000, 899999)
        if kind == "normal":
            units = max(20, int(base * rng.uniform(0.75, 1.35)))
            current = previous + units
        elif kind == "spike":
            units = int(base * rng.uniform(3.0, 5.0)) + 150
            current = previous + units
        elif kind == "drop":
            units = max(2, int(base * rng.uniform(0.05, 0.2)))
            current = previous + units
        elif kind == "reverse":
            units = -rng.randint(200, 4000)
            current = previous + units
        else:  # rollover: meter wraps past 999999, use stays normal
            units = max(20, int(base * rng.uniform(0.8, 1.2)))
            previous = 1000000 - rng.randint(10, max(11, units - 5))
            current = (previous + units) % 1000000
        cases.append({
            "kind": kind,
            "anomaly_label": kind in ("spike", "drop", "reverse"),
            "previous": previous,
            "current": current,
            "history": history,
        })
    return cases
