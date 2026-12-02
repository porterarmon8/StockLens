from datetime import datetime, timezone
import logging
import re

import yfinance as yf

from .metrics import Stock, calculate_metrics

logger = logging.getLogger(__name__)
# yfinance otherwise turns some statement endpoint failures into empty statements.
yf.config.debug.hide_exceptions = False
US_EXCHANGES = {"NMS", "NGM", "NCM", "NYQ", "ASE", "PCX", "BTS", "IEX", "PNK", "OQX", "OQB", "OQZ", "OEM", "YHD"}


class InvalidTicker(Exception):
    pass


class ProviderUnavailable(Exception):
    pass


def normalize_ticker(raw):
    ticker = raw.strip().upper().replace(".", "-")
    if not re.fullmatch(r"[A-Z][A-Z0-9]{0,9}(?:-[A-Z0-9]{1,5})?", ticker):
        raise InvalidTicker()
    return ticker


class YahooProvider:
    def lookup(self, ticker):
        try:
            return self._lookup(ticker)
        except InvalidTicker:
            raise
        except Exception as error:
            logger.warning("Yahoo Finance request failed for %s (%s)", ticker, type(error).__name__)
            raise ProviderUnavailable() from error

    def _lookup(self, ticker):
        quote = yf.Ticker(ticker)
        try:
            info = quote.get_info()
        except Exception as error:
            status = getattr(getattr(error, "response", None), "status_code", None)
            # Verify empty quote responses before classifying a symbol as invalid.
            if status == 404 or isinstance(error, (AttributeError, TypeError)):
                self._check_symbol(ticker)
            raise
        if not info.get("quoteType") or not info.get("exchange"):
            self._check_symbol(ticker)
            raise ProviderUnavailable()
        if info["quoteType"] != "EQUITY" or info["exchange"] not in US_EXCHANGES:
            raise InvalidTicker()

        statement = quote.get_income_stmt(freq="yearly")
        annual_income = {
            column.date(): statement.loc["NetIncome", column] if "NetIncome" in statement.index else None
            for column in statement.columns
        }
        now = datetime.now(timezone.utc)
        years, growth, pe, peg = calculate_metrics(annual_income, info.get("trailingPE"), now.date())
        return Stock(
            ticker=ticker,
            name=info.get("longName") or info.get("shortName") or ticker,
            industry=info.get("industry") or "Unknown",
            fiscal_year_ends=years,
            growth=growth,
            trailing_pe=pe,
            peg=peg,
            fetched_at=now.isoformat(),
        )

    @staticmethod
    def _check_symbol(ticker):
        search = yf.Search(ticker, max_results=10, news_count=0, timeout=8, raise_errors=True)
        # Only a successful search can establish that the exact ticker is absent.
        if not isinstance(search.response.get("quotes"), list):
            raise ProviderUnavailable()
        if not any(row.get("symbol") == ticker for row in search.quotes):
            raise InvalidTicker()
