"""Phase 6: confirm /chat degrades safely when something goes wrong, without
ever exposing internals (exception text, DB details, stack traces) to the
client. Failures are induced via dependency overrides rather than actually
stopping Postgres."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from app.database.connection import get_db
from app.database.seed import seed_knowledge_base
from app.main import app


@pytest.fixture(scope="module", autouse=True)
def seeded_db():
    seed_knowledge_base()
    yield


@pytest.fixture(autouse=True)
def _clear_overrides_after_test():
    yield
    app.dependency_overrides.pop(get_db, None)


def test_database_unavailable_returns_503_without_internals(client):
    def broken_get_db():
        raise OperationalError("SELECT 1", {}, Exception("connection refused"))

    app.dependency_overrides[get_db] = broken_get_db

    response = client.post("/chat", json={"message": "Hello"})

    assert response.status_code == 503
    assert response.json() == {
        "detail": "SafariBot's knowledge base is temporarily unavailable. "
        "Please try again shortly."
    }
    assert "OperationalError" not in response.text
    assert "connection refused" not in response.text


def test_unexpected_exception_returns_generic_500_without_internals():
    # A bare Exception, unlike our registered SQLAlchemyError handler, is
    # handled by Starlette's outer ServerErrorMiddleware, which re-raises
    # after responding so the server log still shows it. TestClient's
    # default re-raises that into the test too; raise_server_exceptions=False
    # asserts on the actual HTTP response instead, same as a real client
    # would see.
    def broken_get_db():
        raise RuntimeError("internal failure touching /etc/shadow with a secret token")

    app.dependency_overrides[get_db] = broken_get_db

    with TestClient(app, raise_server_exceptions=False) as unsafe_client:
        response = unsafe_client.post("/chat", json={"message": "Hello"})

    assert response.status_code == 500
    assert response.json() == {"detail": "Something went wrong. Please try again."}
    assert "secret" not in response.text
    assert "/etc/shadow" not in response.text
    assert "RuntimeError" not in response.text


def test_chat_still_works_once_the_database_is_healthy_again(client):
    response = client.post("/chat", json={"message": "Hello"})
    assert response.status_code == 200
    assert "response" in response.json()
