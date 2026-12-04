from datetime import datetime, timezone
import pytest

from fastapi.testclient import TestClient
from moto import mock_aws

from app.main import create_app
from app.storage import Favorites
from app.metrics import Stock, Metric
from app.provider import InvalidTicker, ProviderUnavailable


class TestProvider:
    __test__ = False

    def lookup(self, ticker):
        if ticker == "UNKNOWN":
            raise InvalidTicker()

        if ticker == "OUTAGE":
            raise ProviderUnavailable()

        return Stock(
            ticker=ticker,
            name=ticker + " Inc.",
            industry="Software",
            price=100,
            fiscal_year_ends=["2025-09-30", "2024-09-30"],
            growth=Metric(value=25, status="ok"),
            trailing_pe=Metric(value=20, status="ok"),
            peg=Metric(value=0.8, status="ok"),
            fetched_at=datetime.now(timezone.utc).isoformat()
        )


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv(
        "DYNAMODB_ENDPOINT_URL",
        "https://dynamodb.us-east-1.amazonaws.com"
    )

    monkeypatch.setenv("DYNAMODB_TABLE", "stocklens-test")

    with mock_aws():
        with TestClient(
            create_app(TestProvider(), Favorites())
        ) as client:
            yield client


def login(client, username):
    data = {
        "username": username,
        "password": "TestPass123"
    }

    assert client.post("/api/register", json=data).status_code == 200

    result = client.post("/api/login", json=data)
    assert result.status_code == 200

    return {
        "Authorization": "Bearer " + result.json()["token"]
    }


def test_health(client):
    assert client.get("/api/health").status_code == 200


def test_guest_search(client):
    result = client.get("/api/stocks/AAPL")

    assert result.status_code == 200
    assert result.json()["price"] == 100
    assert result.json()["peg"]["value"] == 0.8


def test_invalid_stock(client):
    assert client.get("/api/stocks/BAD!").status_code == 404
    assert client.get("/api/stocks/UNKNOWN").status_code == 404


def test_provider_error(client):
    assert client.get("/api/stocks/OUTAGE").status_code == 502


def test_login(client):
    headers = login(client, "student1")

    assert client.get(
        "/api/me", headers=headers
    ).json()["username"] == "student1"


def test_guest_restrictions(client):
    assert client.get("/api/favorites").status_code == 401
    assert client.get("/api/history").status_code == 401
    assert client.put("/api/favorites/AAPL").status_code == 401


def test_personal_favorites(client):
    user1 = login(client, "student1")
    user2 = login(client, "student2")

    assert client.put(
        "/api/favorites/AAPL", headers=user1
    ).status_code == 200

    assert len(client.get(
        "/api/favorites", headers=user1
    ).json()) == 1

    assert client.get(
        "/api/favorites", headers=user2
    ).json() == []


def test_industry_filter(client):
    user = login(client, "student1")

    client.put("/api/favorites/MSFT", headers=user)

    result = client.get(
        "/api/favorites?industry=Software",
        headers=user
    )

    assert len(result.json()) == 1
    assert result.json()[0]["ticker"] == "MSFT"


def test_search_history(client):
    user1 = login(client, "student1")
    user2 = login(client, "student2")

    client.get("/api/stocks/AAPL", headers=user1)

    result = client.get("/api/history", headers=user1)

    assert result.json()[0]["ticker"] == "AAPL"

    assert client.get(
        "/api/history", headers=user2
    ).json() == []


def test_remove_stock(client):
    user = login(client, "student1")

    client.put("/api/favorites/AAPL", headers=user)

    assert client.delete(
        "/api/favorites/AAPL", headers=user
    ).status_code == 204

    assert client.get(
        "/api/favorites", headers=user
    ).json() == []


def test_logout(client):
    user = login(client, "student1")

    assert client.post(
        "/api/logout", headers=user
    ).status_code == 204

    assert client.get(
        "/api/me", headers=user
    ).status_code == 401