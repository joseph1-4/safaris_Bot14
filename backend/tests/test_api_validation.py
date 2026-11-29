import pytest

from app.config import MAX_MESSAGE_LENGTH
from app.database.seed import seed_knowledge_base


@pytest.fixture(scope="module", autouse=True)
def seeded_db():
    seed_knowledge_base()
    yield


def test_valid_message_returns_200(client):
    response = client.post("/chat", json={"message": "Hello"})
    assert response.status_code == 200
    assert "response" in response.json()


def test_empty_message_is_rejected(client):
    response = client.post("/chat", json={"message": ""})
    assert response.status_code == 422


def test_whitespace_only_message_is_rejected(client):
    response = client.post("/chat", json={"message": "   "})
    assert response.status_code == 422


def test_missing_message_field_is_rejected(client):
    response = client.post("/chat", json={})
    assert response.status_code == 422


def test_wrong_type_message_is_rejected(client):
    response = client.post("/chat", json={"message": 12345})
    assert response.status_code == 422


def test_message_at_the_length_limit_is_accepted(client):
    message = "a" * MAX_MESSAGE_LENGTH
    response = client.post("/chat", json={"message": message})
    assert response.status_code == 200


def test_message_over_the_length_limit_is_rejected(client):
    message = "a" * (MAX_MESSAGE_LENGTH + 1)
    response = client.post("/chat", json={"message": message})
    assert response.status_code == 422


def test_validation_errors_do_not_leak_internals(client):
    response = client.post("/chat", json={"message": ""})
    body = response.text
    assert "Traceback" not in body
    assert "sqlalchemy" not in body.lower()
    assert "DATABASE_URL" not in body
