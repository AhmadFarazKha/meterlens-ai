"""Reading plausibility, consumption anomaly checks, estimated bill
impact, and an English + Urdu dispute summary.

Tariff slabs below are a STATED SIMPLE ASSUMPTION for estimating bill
impact in PKR -- not an official DISCO/NEPRA tariff. Replace SLABS with
the household's real tariff before using any number in a real dispute.
"""
from __future__ import annotations

import statistics

# (upper unit limit, PKR per unit) -- assumption, see module docstring.
SLABS = [(100, 22.0), (200, 28.0), (300, 34.0), (700, 40.0),
         (float("inf"), 47.0)]
FIXED_CHARGE_PKR = 200.0
SPIKE_RATIO, SPIKE_MIN_EXCESS = 2.5, 100
DROP_RATIO, DROP_MIN_MEDIAN = 0.35, 80


def estimate_bill_pkr(units: float) -> float:
    """Estimated bill under the stated slab assumption."""
    if units < 0:
        raise ValueError("units cannot be negative")
    bill, lower = FIXED_CHARGE_PKR, 0.0
    for upper, rate in SLABS:
        bill += max(0.0, min(units, upper) - lower) * rate
        lower = upper
        if units <= upper:
            break
    return round(bill, 2)


def check_reading(previous: int, current: int,
                  history_units: list[int] | None = None,
                  digits: int = 6) -> dict:
    """Compare a new reading with the previous reading and the household's
    monthly consumption history. Flags spike / drop / reverse / rollover
    instead of silently accepting an implausible bill."""
    history = [h for h in (history_units or []) if h >= 0][-6:]
    median = statistics.median(history) if history else None
    modulus = 10 ** digits
    raw = current - previous
    rollover_units = (current + modulus - previous) % modulus
    flags: list[str] = []
    if raw >= 0:
        units = raw
    elif median is not None and rollover_units <= max(3 * median, 600):
        units = rollover_units
        flags.append("rollover_verified")
    else:
        units = raw
        flags.append("reverse_reading")
    if units == 0 and (median or 0) > 20:
        flags.append("zero_consumption")
    if median and units > 0:
        if units > SPIKE_RATIO * median and units - median > SPIKE_MIN_EXCESS:
            flags.append("consumption_spike")
        elif units < DROP_RATIO * median and median > DROP_MIN_MEDIAN:
            flags.append("consumption_drop")
    anomaly = any(f in flags for f in
                  ("reverse_reading", "consumption_spike",
                   "consumption_drop", "zero_consumption"))
    bill = estimate_bill_pkr(units) if units >= 0 else None
    expected_bill = estimate_bill_pkr(median) if median else None
    return {
        "previous_reading": previous,
        "current_reading": current,
        "units": units,
        "history_median_units": median,
        "flags": flags,
        "anomaly": anomaly,
        "estimated_bill_pkr": bill,
        "expected_bill_pkr_at_median": expected_bill,
        "excess_pkr_vs_median": (round(bill - expected_bill, 2)
                                 if bill is not None
                                 and expected_bill is not None else None),
        "tariff_note": "PKR slabs are a stated simple assumption, "
                       "not an official tariff",
    }


_FLAG_TEXT = {
    "consumption_spike": (
        "consumption is far above this household's normal month",
        "اس مہینے کی کھپت گھر کی معمول کی کھپت سے بہت زیادہ ہے"),
    "consumption_drop": (
        "consumption dropped far below normal - possible misread or fault",
        "کھپت معمول سے بہت کم ہے، ممکن ہے ریڈنگ غلط ہو یا میٹر میں خرابی ہو"),
    "reverse_reading": (
        "new reading is lower than the previous reading with no plausible "
        "rollover - likely a misread or wrong meter",
        "نئی ریڈنگ پچھلی ریڈنگ سے کم ہے اور یہ معمول کے مطابق ممکن نہیں، "
        "ممکن ہے ریڈنگ غلط لکھی گئی ہو"),
    "zero_consumption": (
        "zero units recorded while the household normally uses power",
        "صفر یونٹ درج ہوئے ہیں جبکہ گھر میں معمول کے مطابق بجلی استعمال ہوتی ہے"),
    "rollover_verified": (
        "meter rolled over past its maximum and the wrapped consumption "
        "matches normal use - verified, no dispute needed",
        "میٹر اپنی حد سے آگے بڑھ کر دوبارہ شروع ہوا ہے اور کھپت معمول کے "
        "مطابق ہے، یہ درست ہے"),
}


def dispute_summary(case: dict) -> dict:
    """English + Urdu (Arabic/Urdu script) summary a household can take
    to the billing office, built only from the checked numbers."""
    en = [f"Previous reading {case['previous_reading']}, new reading "
          f"{case['current_reading']}: {case['units']} units."]
    ur = [f"پچھلی ریڈنگ {case['previous_reading']}، نئی ریڈنگ "
          f"{case['current_reading']}، کل {case['units']} یونٹ۔"]
    if case["history_median_units"] is not None:
        en.append(f"Normal month for this household: about "
                  f"{case['history_median_units']:.0f} units.")
        ur.append(f"اس گھر کی معمول کی ماہانہ کھپت تقریباً "
                  f"{case['history_median_units']:.0f} یونٹ ہے۔")
    for flag in case["flags"]:
        if flag in _FLAG_TEXT:
            en.append("Finding: " + _FLAG_TEXT[flag][0] + ".")
            ur.append("نتیجہ: " + _FLAG_TEXT[flag][1] + "۔")
    if not case["anomaly"] and not case["flags"]:
        en.append("Finding: reading matches normal use - verified.")
        ur.append("نتیجہ: ریڈنگ معمول کے مطابق ہے، تصدیق شدہ ہے۔")
    if case["estimated_bill_pkr"] is not None:
        en.append(f"Estimated bill PKR {case['estimated_bill_pkr']:,.0f} "
                  f"(simple slab assumption, not official tariff).")
        ur.append(f"اندازاً بل {case['estimated_bill_pkr']:,.0f} روپے "
                  f"(یہ سادہ اندازہ ہے، سرکاری نرخ نہیں)۔")
    if case["anomaly"] and (case["excess_pkr_vs_median"] or 0) > 0:
        en.append(f"That is about PKR "
                  f"{case['excess_pkr_vs_median']:,.0f} above a normal "
                  f"month - amount worth disputing with photo proof.")
        ur.append(f"یہ معمول کے مہینے سے تقریباً "
                  f"{case['excess_pkr_vs_median']:,.0f} روپے زیادہ ہے، "
                  f"تصویری ثبوت کے ساتھ اس پر اعتراض بنتا ہے۔")
    return {"english": " ".join(en), "urdu": " ".join(ur)}
