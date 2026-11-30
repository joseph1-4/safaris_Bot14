"""Phase 6 edge cases the QA table calls out explicitly: very long input,
purely numeric/symbolic input, and a message that matches almost every
intent at once -- plus a basic response-time sanity check."""

import time

import pytest

from app.config import MAX_MESSAGE_LENGTH
from app.database.seed import KNOWLEDGE_BASE, seed_knowledge_base


@pytest.fixture(scope="module", autouse=True)
def seeded_db():
    seed_knowledge_base()
    yield


def test_long_but_valid_message_is_handled_gracefully(client):
    message = "I would like to know the price. " * 10
    assert len(message) <= MAX_MESSAGE_LENGTH
    response = client.post("/chat", json={"message": message})
    assert response.status_code == 200
    assert "response" in response.json()


def test_purely_numeric_message_does_not_crash(client):
    response = client.post("/chat", json={"message": "12345"})
    assert response.status_code == 200


def test_purely_symbolic_message_does_not_crash(client):
    response = client.post("/chat", json={"message": "!!! ??? ###"})
    assert response.status_code == 200


def test_message_matching_almost_every_intent_resolves_decisively(client):
    # One keyword from each of the 10 intents, with INT07 appearing twice
    # (airport + taxi) so it has an unambiguous highest score (6 vs everyone
    # else's 1-3) despite nine other intents also matching.
    message = (
        "Hello hotel price booking destination swimming pool airport "
        "taxi payment contact goodbye"
    )
    expected = next(entry["response"] for entry in KNOWLEDGE_BASE if entry["code"] == "INT07")
    response = client.post("/chat", json={"message": message})
    assert response.status_code == 200
    assert response.json()["response"] == expected


def test_chat_responds_quickly(client):
    message = (
        "Hello hotel price booking destination swimming pool airport "
        "taxi payment contact goodbye"
    )
    start = time.perf_counter()
    response = client.post("/chat", json={"message": message})
    elapsed = time.perf_counter() - start

    assert response.status_code == 200
    assert elapsed < 2.0
