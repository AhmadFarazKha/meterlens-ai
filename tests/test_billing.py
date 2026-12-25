"""Billing plausibility / anomaly / dispute-summary tests."""

from meterlens.billing import (check_reading, dispute_summary,
                               estimate_bill_pkr)

HISTORY = [210, 235, 228, 240, 225, 232]  # median 230


def test_bill_zero_units_is_fixed_charge():
    assert estimate_bill_pkr(0) == 200.0


def test_bill_first_slab():
    assert estimate_bill_pkr(100) == 200 + 100 * 22


def test_bill_crosses_slabs():
    # 100@22 + 100@28 + 50@34 + fixed 200
    assert estimate_bill_pkr(250) == 200 + 2200 + 2800 + 1700


def test_bill_rejects_negative():
    try:
        estimate_bill_pkr(-5)
        raise AssertionError("expected ValueError")
    except ValueError:
        pass


def test_normal_month_verified_no_anomaly():
    case = check_reading(47980, 48213, HISTORY)
    assert case["units"] == 233 and not case["anomaly"]
    assert case["flags"] == []


def test_spike_flagged_with_excess_pkr():
    case = check_reading(50980, 51980, HISTORY)
    assert "consumption_spike" in case["flags"] and case["anomaly"]
    assert case["excess_pkr_vs_median"] > 0


def test_moderate_summer_rise_not_flagged():
    case = check_reading(47980, 48340, HISTORY)  # 360 units, ~1.6x median
    assert not case["anomaly"]


def test_drop_flagged():
    case = check_reading(47980, 48010, HISTORY)  # 30 units
    assert "consumption_drop" in case["flags"] and case["anomaly"]


def test_reverse_reading_flagged():
    case = check_reading(48213, 47980, HISTORY)
    assert "reverse_reading" in case["flags"] and case["anomaly"]
    assert case["estimated_bill_pkr"] is None


def test_rollover_verified_not_anomaly():
    case = check_reading(999900, 130, HISTORY)  # wraps: 230 units
    assert case["units"] == 230
    assert "rollover_verified" in case["flags"] and not case["anomaly"]


def test_zero_consumption_flagged():
    case = check_reading(48213, 48213, HISTORY)
    assert "zero_consumption" in case["flags"] and case["anomaly"]


def test_no_history_still_checks_reverse():
    case = check_reading(5000, 4000, [])
    assert case["anomaly"] and case["history_median_units"] is None


def test_tariff_assumption_stated():
    case = check_reading(47980, 48213, HISTORY)
    assert "not an official tariff" in case["tariff_note"]


def test_dispute_summary_english_and_urdu():
    summary = dispute_summary(check_reading(50980, 51980, HISTORY))
    assert "1000 units" in summary["english"]
    assert "یونٹ" in summary["urdu"]
    assert "PKR" in summary["english"]


def test_dispute_summary_verified_wording():
    summary = dispute_summary(check_reading(47980, 48213, HISTORY))
    assert "verified" in summary["english"]
    assert "تصدیق" in summary["urdu"]
