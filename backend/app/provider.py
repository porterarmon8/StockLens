import re
import logging
import yfinance as yf

from datetime import datetime, timezone
from .metrics import Stock, calculate_metrics, finite_number


logger = logging.getLogger(__name__)
yf.config.debug.hide_exceptions = False

US_EXCHANGES = {
    "NMS", "NGM", "NCM", "NYQ", "ASE",
    "PCX", "BTS", "IEX", "PNK", "OQX",
    "OQB", "OQZ", "OEM", "YHD"
}


class InvalidTicker(Exception):
    pass


class ProviderUnavailable(Exception):
    pass


def normalize_ticker(raw):
    ticker = raw.strip().upper().replace(".", "-")

    if not re.fullmatch(
        r"[A-Z][A-Z0-9]{0,9}(?:-[A-Z0-9]{1,5})?",
        ticker
    ):
        raise InvalidTicker()

    return ticker


class YahooProvider:

    def lookup(self, ticker):
        try:
            return self.get_stock(ticker)

        except InvalidTicker:
            raise

        except Exception as error:
            logger.warning("Stock lookup failed: %s", ticker)
            raise ProviderUnavailable() from error

    def get_stock(self, ticker):
        quote = yf.Ticker(ticker)

        try:
            info = quote.get_info()

        except Exception as error:
            status = getattr(
                getattr(error, "response", None),
                "status_code", None
            )

            if status == 404 or isinstance(error, (AttributeError, TypeError)):
                self.check_symbol(ticker)

            raise

        # Confirm the ticker is a supported US stock

        if not info.get("quoteType") or not info.get("exchange"):
            self.check_symbol(ticker)
            raise ProviderUnavailable()

        if (
            info["quoteType"] != "EQUITY"
            or info["exchange"] not in US_EXCHANGES
        ):
            raise InvalidTicker()

        # Latest available regular-session market price

        price = finite_number(info.get("regularMarketPrice"))
        previous_close = finite_number(
            info.get("regularMarketPreviousClose")
        )

        change = None
        change_percent = None

        if price is not None and previous_close is not None:
            change = price - previous_close

            if previous_close > 0:
                change_percent = change / previous_close * 100

        # Actual market quote timestamp

        quote_time = None
        market_time = finite_number(info.get("regularMarketTime"))

        if market_time is not None and market_time > 0:
            quote_time = datetime.fromtimestamp(
                market_time, timezone.utc
            ).isoformat()

        # Retrieve annual net income

        statement = quote.get_income_stmt(freq="yearly")

        annual_income = {
            column.date(): statement.loc["NetIncome", column]
            for column in statement.columns
            if "NetIncome" in statement.index
        }

        now = datetime.now(timezone.utc)

        years, growth, pe, peg = calculate_metrics(
            annual_income,
            info.get("trailingPE"),
            now.date()
        )

        current_income = (
            finite_number(annual_income[years[0]])
            if len(years) >= 1 else None
        )

        previous_income = (
            finite_number(annual_income[years[1]])
            if len(years) >= 2 else None
        )

        return Stock(
            ticker=ticker,
            name=info.get("longName") or info.get("shortName") or ticker,
            industry=info.get("industry") or "Unknown",

            price=price,
            change=change,
            change_percent=change_percent,
            currency=info.get("currency"),
            quote_time=quote_time,
            market_state=info.get("marketState"),
            delay_minutes=finite_number(info.get("exchangeDataDelayedBy")),

            current_income=current_income,
            previous_income=previous_income,
            financial_currency=info.get("financialCurrency"),

            fiscal_year_ends=years,
            growth=growth,
            trailing_pe=pe,
            peg=peg,

            fetched_at=now.isoformat()
        )

    @staticmethod
    def check_symbol(ticker):
        search = yf.Search(
            ticker,
            max_results=10,
            news_count=0,
            timeout=8,
            raise_errors=True
        )

        if not isinstance(search.response.get("quotes"), list):
            raise ProviderUnavailable()

        if not any(
            item.get("symbol") == ticker
            for item in search.quotes
        ):
            raise InvalidTicker()