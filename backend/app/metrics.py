from datetime import date
from math import isfinite
from pydantic import BaseModel


class Metric(BaseModel):
    value: float | None = None
    status: str


def finite_number(value):
    try:
        number = float(value)
        return number if isfinite(number) else None
    except (TypeError, ValueError, OverflowError):
        return None


def calculate_metrics(annual_income, trailing_pe, today):
    years = sorted(
        [day for day in annual_income if day < today],
        reverse=True
    )[:2]

    growth = Metric(status="missing")

    if len(years) == 2:
        current = finite_number(annual_income[years[0]])
        prior = finite_number(annual_income[years[1]])

        if current is not None and prior is not None:
            if prior <= 0:
                growth = Metric(status="nonpositive_base")
            else:
                value = finite_number((current - prior) / prior * 100)

                if value is not None:
                    growth = Metric(
                        value=value,
                        status="ok" if value > 0 else "nonpositive"
                    )

    pe_value = finite_number(trailing_pe)

    if pe_value is None:
        pe = Metric(status="missing")
    else:
        pe = Metric(
            value=pe_value,
            status="ok" if pe_value > 0 else "nonpositive"
        )

    peg = Metric(status="missing")

    if growth.status == "ok" and pe.status == "ok":
        value = finite_number(pe.value / growth.value)

        if value is not None:
            peg = Metric(value=value, status="ok")

    elif any(
        metric.status.startswith("nonpositive")
        for metric in (growth, pe)
    ):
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