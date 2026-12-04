import re
import logging
import yfinance as yf

from datetime import datetime, timezone
from .metrics import Stock, calculate_metrics, finite_number


logger = logging.getLogger(__name__)
yf.config.debug.hide_exceptions = False

US_EXCHANGES = {
    "NMS", "NGM", "NCM", "NYQ", "ASE", "PCX",
    "BTS", "IEX", "PNK", "OQX", "OQB", "OEM", "OQZ", "YHD"
}


class InvalidTicker(Exception):
    pass


class ProviderUnavailable(Exception):
    pass


# Validate ticker symbols

def normalize_ticker(raw):
    ticker = raw.strip().upper().replace(".", "-")

    if not re.fullmatch(r"[A-Z][A-Z0-9]{0,9}(?:-[A-Z0-9]{1,5})?", ticker):
        raise InvalidTicker()

    return ticker


class YahooProvider:

    # Retrieve stock information and handle errors

    def lookup(self, ticker):
        try:
            return self.get_stock(ticker)
        except InvalidTicker:
            raise
        except Exception as error:
            logger.warning("Stock lookup failed: %s", ticker)
            raise ProviderUnavailable() from error

    # Retrieve and validate company information

    def get_info(self, quote, ticker):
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

        if not info.get("quoteType") or not info.get("exchange"):
            self.check_symbol(ticker)
            raise ProviderUnavailable()

        if (
            info["quoteType"] != "EQUITY"
            or info["exchange"] not in US_EXCHANGES
        ):
            raise InvalidTicker()

        return info

    # Retrieve market price and daily change

    def market_data(self, info):
        price = finite_number(info.get("regularMarketPrice"))
        previous = finite_number(info.get("regularMarketPreviousClose"))
        market_time = finite_number(info.get("regularMarketTime"))

        change = None
        percent = None

        if price is not None and previous is not None:
            change = price - previous

            if previous > 0:
                percent = change / previous * 100

        return {
            "price": price,
            "change": change,
            "change_percent": percent,
            "currency": info.get("currency"),
            "quote_time": datetime.fromtimestamp(
                market_time, timezone.utc
            ).isoformat() if market_time and market_time > 0 else None,
            "market_state": info.get("marketState"),
            "delay_minutes": finite_number(
                info.get("exchangeDataDelayedBy")
            )
        }

    # Retrieve financial information and calculate metrics

    def get_stock(self, ticker):
        quote = yf.Ticker(ticker)
        info = self.get_info(quote, ticker)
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

        return Stock(
            ticker=ticker,
            name=info.get("longName") or info.get("shortName") or ticker,
            industry=info.get("industry") or "Unknown",

            **self.market_data(info),

            current_income=finite_number(
                annual_income[years[0]]
            ) if years else None,

            previous_income=finite_number(
                annual_income[years[1]]
            ) if len(years) > 1 else None,

            financial_currency=info.get("financialCurrency"),
            fiscal_year_ends=years,
            growth=growth,
            trailing_pe=pe,
            peg=peg,
            fetched_at=now.isoformat()
        )

    # Confirm whether an unknown ticker exists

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