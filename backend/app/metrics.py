from datetime import date
from math import isfinite
from typing import Optional

from pydantic import BaseModel


class Metric(BaseModel):
    value: Optional[float] = None
    status: str


def finite_number(value):
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if isfinite(number) else None


def annual_growth(years, annual_income):
    if len(years) < 2:
        return Metric(status="missing")
    # Allow 52/53-week fiscal years and month-end normalization by the provider.
    if not 330 <= (years[0] - years[1]).days <= 400:
        return Metric(status="nonannual_gap")

    current, prior = (finite_number(annual_income[day]) for day in years)
    if current is None or prior is None:
        return Metric(status="missing")
    if prior <= 0:
        return Metric(status="nonpositive_base")
    value = finite_number((current - prior) / prior * 100)
    if value is None:
        return Metric(status="missing")
    return Metric(value=value, status="ok" if value > 0 else "nonpositive")


def calculate_metrics(annual_income, trailing_pe, today):
    years = sorted((day for day in annual_income if day < today), reverse=True)[:2]
    growth = annual_growth(years, annual_income)

    pe_value = finite_number(trailing_pe)
    pe = Metric(status="missing") if pe_value is None else Metric(
        value=pe_value, status="ok" if pe_value > 0 else "nonpositive"
    )
    peg = Metric(status="missing")
    if growth.status == pe.status == "ok":
        value = finite_number(pe.value / growth.value)
        if value is not None:
            peg = Metric(value=value, status="ok")
    elif growth.status == "nonannual_gap":
        peg = Metric(status="nonannual_gap")
    elif any(metric.status.startswith("nonpositive") for metric in (pe, growth)):
        peg = Metric(status="nonpositive_input")

    return years, growth, pe, peg


class Stock(BaseModel):
    ticker: str
    name: str
    industry: str

    price: float | None = None
    change: float | None = None
    change_percent: float | None = None
    currency: str | None = None
    quote_time: str | None = None
    market_state: str | None = None
    delay_minutes: float | None = None

    current_income: float | None = None
    previous_income: float | None = None
    financial_currency: str | None = None

    fiscal_year_ends: list[date]

    growth: Metric
    trailing_pe: Metric
    peg: Metric

    fetched_at: str


class Favorite(Stock):
    saved_at: str