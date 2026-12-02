from types import SimpleNamespace
from unittest.mock import Mock

import pandas as pd
import pytest

from app import provider


def fake_quote(monkeypatch):
    quote = Mock()
    quote.get_info.return_value = {
        "quoteType": "EQUITY", "exchange": "NMS", "trailingPE": 20, "industry": "Software",
    }
    quote.get_income_stmt.return_value = pd.DataFrame(
        [[100, 125]], index=["NetIncome"], columns=pd.to_datetime(["2024-09-28", "2025-09-27"])
    )
    monkeypatch.setattr(provider.yf, "Ticker", lambda ticker: quote)
    return quote


def test_extracts_annual_yahoo_fields(monkeypatch):
    quote = fake_quote(monkeypatch)
    stock = provider.YahooProvider().lookup("AAPL")
    quote.get_income_stmt.assert_called_once_with(freq="yearly")
    assert stock.peg.value == pytest.approx(0.8)
    assert stock.industry == "Software"


def test_recognized_symbol_without_a_statement(monkeypatch):
    quote = fake_quote(monkeypatch)
    quote.get_income_stmt.return_value = pd.DataFrame()
    stock = provider.YahooProvider().lookup("AAPL")
    assert stock.growth.status == "missing"
    assert stock.trailing_pe.value == 20


def test_successful_search_confirms_invalid_symbol(monkeypatch):
    quote = fake_quote(monkeypatch)
    quote.get_info.return_value = {}
    monkeypatch.setattr(provider.yf, "Search", lambda *args, **kw: SimpleNamespace(
        response={"quotes": []}, quotes=[],
    ))
    with pytest.raises(provider.InvalidTicker):
        provider.YahooProvider().lookup("ZZZXXQ")


def test_income_endpoint_failure_is_upstream(monkeypatch):
    quote = fake_quote(monkeypatch)
    quote.get_income_stmt.side_effect = TimeoutError()
    with pytest.raises(provider.ProviderUnavailable):
        provider.YahooProvider().lookup("AAPL")


def test_quote_network_failure_is_upstream(monkeypatch):
    quote = fake_quote(monkeypatch)
    quote.get_info.side_effect = TimeoutError()
    with pytest.raises(provider.ProviderUnavailable):
        provider.YahooProvider().lookup("AAPL")


def test_fund_is_outside_stock_scope(monkeypatch):
    quote = fake_quote(monkeypatch)
    quote.get_info.return_value["quoteType"] = "ETF"
    with pytest.raises(provider.InvalidTicker):
        provider.YahooProvider().lookup("SPY")
