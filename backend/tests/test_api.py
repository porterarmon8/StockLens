from datetime import datetime, timezone
import os
from uuid import uuid4

from fastapi.testclient import TestClient
from moto import mock_aws
import pytest

from app.main import create_app
from app.metrics import Metric, Stock
from app.provider import InvalidTicker, ProviderUnavailable
from app.storage import Favorites, INDUSTRY_INDEX


class FixtureProvider:
    def lookup(self, ticker):
        if ticker == "UNKNOWN":
            raise InvalidTicker()
        if ticker == "OUTAGE":
            raise ProviderUnavailable()
        return Stock(
            ticker=ticker, name=ticker + " Inc.", industry="Software" if ticker == "MSFT" else "Auto",
            fiscal_year_ends=["2025-09-30", "2024-09-30"],
            growth=Metric(status="ok", value=25), trailing_pe=Metric(status="ok", value=20),
            peg=Metric(status="ok", value=0.8), fetched_at=datetime.now(timezone.utc).isoformat(),
        )


@pytest.fixture
def database(monkeypatch):
    endpoint = os.getenv("STOCKLENS_TEST_DYNAMODB_URL")
    monkeypatch.setenv("DYNAMODB_TABLE", f"stocklens-test-{uuid4().hex}")
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "local")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "local")
    if endpoint:
        monkeypatch.setenv("DYNAMODB_ENDPOINT_URL", endpoint)
        repository = Favorites()
        yield repository
        repository.table.delete()
    else:
        # Moto intercepts AWS requests in process. No network or real account is used.
        monkeypatch.setenv("DYNAMODB_ENDPOINT_URL", "https://dynamodb.us-east-1.amazonaws.com")
        with mock_aws():
            yield Favorites()


def test_lookup_distinguishes_invalid_symbol_and_provider_error(database):
    with TestClient(create_app(FixtureProvider(), database)) as client:
        assert client.get("/api/health").json() == {"status": "ok"}
        assert client.get("/api/stocks/%20msft%20").json()["peg"]["value"] == 0.8
        for ticker in ("UNKNOWN", "BAD!"):
            response = client.get(f"/api/stocks/{ticker}")
            assert response.status_code == 404
            assert response.json()["code"] == "invalid_ticker"
        response = client.get("/api/stocks/OUTAGE")
        assert response.status_code == 502
        assert response.json()["code"] == "upstream_unavailable"


def test_save_filter_persist_and_remove(database):
    provider = FixtureProvider()
    with TestClient(create_app(provider, database)) as client:
        assert client.get("/api/favorites").json() == []
        saved = client.put("/api/favorites/msft").json()
        assert saved["ticker"] == "MSFT"
        assert saved["industry"] == "Software"
        assert saved["peg"]["value"] == 0.8
        assert datetime.fromisoformat(saved["saved_at"]).tzinfo is not None
        assert client.put("/api/favorites/MSFT").json() == saved
        assert database.save(provider.lookup("MSFT")) == database.get("MSFT")
        assert client.put("/api/favorites/TSLA").status_code == 200
        assert client.get("/api/favorites?industry=Software").json() == [saved]
        indexes = database.table.global_secondary_indexes
        assert indexes[0]["IndexName"] == INDUSTRY_INDEX
    with TestClient(create_app(provider, Favorites())) as client:
        assert len(client.get("/api/favorites").json()) == 2
        assert client.delete("/api/favorites/MSFT").status_code == 204
        assert client.delete("/api/favorites/MSFT").status_code == 204
        assert client.get("/api/favorites?industry=Software").json() == []
        assert [row["ticker"] for row in client.get("/api/favorites").json()] == ["TSLA"]
