import pytest

from app import config
from app.database.seed import seed_knowledge_base


@pytest.fixture(scope="module", autouse=True)
def seeded_db():
    seed_knowledge_base()
    yield


def test_requests_within_the_limit_all_succeed(client, monkeypatch):
    monkeypatch.setattr(config, "RATE_LIMIT_MAX_REQUESTS", 3)
    monkeypatch.setattr(config, "RATE_LIMIT_WINDOW_SECONDS", 60)

    for _ in range(3):
        response = client.post("/chat", json={"message": "Hello"})
        assert response.status_code == 200


def test_requests_past_the_limit_get_429(client, monkeypatch):
    monkeypatch.setattr(config, "RATE_LIMIT_MAX_REQUESTS", 3)
    monkeypatch.setattr(config, "RATE_LIMIT_WINDOW_SECONDS", 60)

    for _ in range(3):
        client.post("/chat", json={"message": "Hello"})

    response = client.post("/chat", json={"message": "Hello"})
    assert response.status_code == 429
    assert response.json() == {
        "detail": "Too many requests. Please slow down and try again shortly."
    }


def test_limit_resets_once_the_window_has_elapsed(client, monkeypatch):
    monkeypatch.setattr(config, "RATE_LIMIT_MAX_REQUESTS", 2)
    monkeypatch.setattr(config, "RATE_LIMIT_WINDOW_SECONDS", 0)  # window already elapsed

    for _ in range(5):
        response = client.post("/chat", json={"message": "Hello"})
        assert response.status_code == 200


def test_rejected_validation_failures_still_consume_rate_limit_capacity(client, monkeypatch):
    """Documents current, verified behaviour raised in a QA review: the rate
    limiter (app/rate_limit.py) runs as a route dependency and records a
    request regardless of what the Pydantic body validation later decides,
    so a guest who only ever sends invalid messages (too long/empty) can
    still be locked out with zero successful replies. This is a deliberate
    trade-off, not an oversight -- exempting invalid requests would let
    cheap 422s bypass the limiter entirely -- and is pinned here so a future
    change to either enforce_rate_limit() or the validation order can't
    silently flip it without a reviewer noticing."""
    monkeypatch.setattr(config, "RATE_LIMIT_MAX_REQUESTS", 3)
    monkeypatch.setattr(config, "RATE_LIMIT_WINDOW_SECONDS", 60)

    too_long = "a" * 600
    for _ in range(3):
        response = client.post("/chat", json={"message": too_long})
        assert response.status_code == 422

    response = client.post("/chat", json={"message": "Hello"})
    assert response.status_code == 429
