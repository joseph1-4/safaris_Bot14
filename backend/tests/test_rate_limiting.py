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
