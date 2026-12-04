import re

from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, Response
from fastapi.security import HTTPBearer
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from botocore.exceptions import ClientError, BotoCoreError
from starlette.concurrency import run_in_threadpool

from .auth import hash_password, verify_password, create_token
from .provider import (
    YahooProvider, normalize_ticker,
    InvalidTicker, ProviderUnavailable
)
from .storage import Favorites


class Credentials(BaseModel):
    username: str = Field(min_length=3, max_length=32)
    password: str = Field(min_length=8, max_length=128)


def create_app(provider=None, favorites=None):
    database = favorites or Favorites()
    provider = provider or YahooProvider()
    security = HTTPBearer(auto_error=False)

    @asynccontextmanager
    async def lifespan(app):
        await run_in_threadpool(database.initialize)
        yield

    app = FastAPI(title="StockLens", lifespan=lifespan)

    # Optional authentication for stock searches

    def optional_user(auth=Depends(security)):
        if not auth:
            return None

        username = database.get_session(auth.credentials)

        if not username:
            raise HTTPException(401, "Session expired. Please log in.")

        return username

    # Required authentication for personal data

    def current_user(username=Depends(optional_user)):
        if not username:
            raise HTTPException(401, "Please log in.")

        return username

    # Error handling

    @app.exception_handler(InvalidTicker)
    async def invalid(request, error):
        return JSONResponse(
            status_code=404,
            content={
                "code": "invalid_ticker",
                "message": "Invalid stock ticker."
            }
        )

    @app.exception_handler(ProviderUnavailable)
    async def unavailable(request, error):
        return JSONResponse(
            status_code=502,
            content={"message": "Market data temporarily unavailable."}
        )

    @app.exception_handler(ClientError)
    @app.exception_handler(BotoCoreError)
    async def database_error(request, error):
        return JSONResponse(
            status_code=503,
            content={"message": "Database temporarily unavailable."}
        )

    @app.get("/api/health")
    def health():
        database.table.load()
        return {"status": "ok"}

    # Registration

    @app.post("/api/register")
    def register(data: Credentials):
        username = data.username.strip().lower()

        if not re.fullmatch(r"[a-z0-9_]{3,32}", username):
            raise HTTPException(400, "Invalid username.")

        try:
            database.create_user(
                username, hash_password(data.password)
            )
        except database.table.meta.client.exceptions.ConditionalCheckFailedException:
            raise HTTPException(409, "Username already exists.")

        return {"message": "Account created."}

    # Login

    @app.post("/api/login")
    def login(data: Credentials):
        username = data.username.strip().lower()
        user = database.get_user(username)

        if not user or not verify_password(
            data.password, user["password"]
        ):
            raise HTTPException(401, "Incorrect username or password.")

        token = create_token()
        database.save_session(token, username)

        return {"username": username, "token": token}

    # Logout

    @app.post("/api/logout")
    def logout(auth=Depends(security)):
        if auth:
            database.delete_session(auth.credentials)

        return Response(status_code=204)

    @app.get("/api/me")
    def me(username=Depends(current_user)):
        return {"username": username}

    # Stock lookup: available to everyone

    @app.get("/api/stocks/{ticker}")
    def stock(ticker: str, username=Depends(optional_user)):
        result = provider.lookup(normalize_ticker(ticker))

        if username:
            database.save_search(username, result.ticker)

        return result

    # Personal favorites

    @app.get("/api/favorites")
    def favorites(
        industry: str = None,
        username=Depends(current_user)
    ):
        return database.list(username, industry)

    @app.put("/api/favorites/{ticker}")
    def save(ticker: str, username=Depends(current_user)):
        stock = provider.lookup(normalize_ticker(ticker))
        return database.save(username, stock)

    @app.delete("/api/favorites/{ticker}")
    def remove(ticker: str, username=Depends(current_user)):
        database.remove(username, normalize_ticker(ticker))
        return Response(status_code=204)

    # Personal search history

    @app.get("/api/history")
    def history(username=Depends(current_user)):
        return database.history(username)

    return app


app = create_app()