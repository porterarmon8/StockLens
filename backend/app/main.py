from contextlib import asynccontextmanager
import logging
from typing import Optional

from botocore.exceptions import BotoCoreError, ClientError
from fastapi import FastAPI, Query, Response
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from .metrics import Favorite, Stock
from .provider import InvalidTicker, ProviderUnavailable, YahooProvider, normalize_ticker
from .storage import Favorites

logger = logging.getLogger(__name__)


def create_app(provider=None, favorites=None):
    provider = provider if provider is not None else YahooProvider()

    @asynccontextmanager
    async def lifespan(app):
        app.state.favorites = favorites if favorites is not None else Favorites()
        await run_in_threadpool(app.state.favorites.initialize)
        yield

    api = FastAPI(title="StockLens", lifespan=lifespan)

    @api.exception_handler(InvalidTicker)
    async def invalid_ticker(request, error):
        return JSONResponse(status_code=404, content={
            "code": "invalid_ticker", "message": "Enter a listed US stock symbol such as AAPL or BRK-B."
        })

    @api.exception_handler(ProviderUnavailable)
    async def provider_error(request, error):
        return JSONResponse(status_code=502, content={
            "code": "upstream_unavailable", "message": "Market data is temporarily unavailable. Try again shortly."
        })

    @api.exception_handler(BotoCoreError)
    @api.exception_handler(ClientError)
    async def storage_error(request, error):
        logger.warning("DynamoDB request failed (%s)", type(error).__name__)
        return JSONResponse(status_code=503, content={
            "code": "storage_unavailable", "message": "The watchlist is temporarily unavailable."
        })

    @api.get("/api/health")
    def health():
        api.state.favorites.table.load()
        return {"status": "ok"}

    @api.get("/api/stocks/{ticker}", response_model=Stock)
    def stock(ticker: str):
        return provider.lookup(normalize_ticker(ticker))

    @api.get("/api/favorites", response_model=list[Favorite])
    def list_favorites(industry: Optional[str] = Query(None, min_length=1, max_length=200)):
        return api.state.favorites.list(industry)

    @api.put("/api/favorites/{ticker}", response_model=Favorite)
    def save_favorite(ticker: str):
        ticker = normalize_ticker(ticker)
        return api.state.favorites.get(ticker) or api.state.favorites.save(provider.lookup(ticker))

    @api.delete("/api/favorites/{ticker}", status_code=204)
    def remove_favorite(ticker: str):
        api.state.favorites.remove(normalize_ticker(ticker))
        return Response(status_code=204)

    return api


app = create_app()
