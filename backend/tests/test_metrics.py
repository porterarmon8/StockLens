from datetime import date

import pytest

from app.metrics import calculate_metrics

OLD = date(2023, 9, 30)
PRIOR = date(2024, 9, 28)
RECENT = date(2025, 9, 27)
TODAY = date(2025, 11, 30)


def test_uses_latest_two_completed_fiscal_periods_and_percentage_points():
    years, growth, pe, peg = calculate_metrics(
        {OLD: 50, PRIOR: 100, date(2026, 9, 26): 900, RECENT: 125}, 20, TODAY
    )
    assert years == [RECENT, PRIOR]
    assert growth.value == 25
    assert pe.value == 20
    assert peg.value == pytest.approx(0.8)


@pytest.mark.parametrize(
    "prior,current,pe,growth_status,pe_status,peg_status",
    [
        (0, 110, 10, "nonpositive_base", "ok", "nonpositive_input"),
        (-100, 110, 10, "nonpositive_base", "ok", "nonpositive_input"),
        (100, 100, 10, "nonpositive", "ok", "nonpositive_input"),
        (100, 70, 10, "nonpositive", "ok", "nonpositive_input"),
        (100, 125, 0, "ok", "nonpositive", "nonpositive_input"),
        (100, 125, -3, "ok", "nonpositive", "nonpositive_input"),
        (100, float("nan"), 10, "missing", "ok", "missing"),
        (100, 110, float("inf"), "ok", "missing", "missing"),
    ],
)
def test_unavailable_peg(prior, current, pe, growth_status, pe_status, peg_status):
    _, growth, trailing_pe, peg = calculate_metrics({PRIOR: prior, RECENT: current}, pe, TODAY)
    assert (growth.status, trailing_pe.status, peg.status) == (growth_status, pe_status, peg_status)
    assert peg.value is None


def test_missing_recent_value_does_not_substitute_an_older_year():
    years, growth, _, _ = calculate_metrics({OLD: 50, PRIOR: 100, RECENT: None}, 20, TODAY)
    assert years == [RECENT, PRIOR]
    assert growth.value is None


def test_skipped_annual_period_cannot_be_reported_as_one_year_growth():
    years, growth, pe, peg = calculate_metrics({OLD: 50, RECENT: 125}, 20, TODAY)
    assert years == [RECENT, OLD]
    assert growth.value is None and growth.status == "nonannual_gap"
    assert peg.value is None and peg.status == "nonannual_gap"
    assert pe.value == 20
