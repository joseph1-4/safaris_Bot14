"""Phase 8B.3: API, Security and Reliability QA.

Closes the two coverage gaps flagged in PHASE_8B1_QA_BASELINE_REPORT.md
(no automated test for malformed JSON or /health) and adds regression
coverage for the security-relevant behaviours the brief asks to verify:
no raw user input is ever reflected back into a /chat response (the
structural reason this app has no XSS/injection surface via the chat
response itself), the rate limiter ignores X-Forwarded-For rather than
trusting it, no CORS policy is granted to a cross-origin caller, and a
SQL-injection-style payload is handled like any other message with no
effect on the stored knowledge base.

Database failures continue to be simulated via dependency overrides
(get_db), exactly like test_api_reliability.py -- the real dev Postgres
instance is never stopped or altered to produce these results.
"""

import pytest

from app import config
from app.database.models import Intent
from app.database.seed import KNOWLEDGE_BASE, seed_knowledge_base
from app.database.connection import SessionLocal
from chatbot.decision_engine import FALLBACK_RESPONSE

RESPONSE_TEXTS = {entry["response"] for entry in KNOWLEDGE_BASE}


@pytest.fixture(scope="module", autouse=True)
def seeded_db():
    seed_knowledge_base()
    yield


# --- API: gaps identified in Phase 8B.1 ---


def test_malformed_json_returns_422_without_internals(client):
    response = client.post(
        "/chat",
        headers={"Content-Type": "application/json"},
        content=b'{"message": "Hello"',  # deliberately truncated
    )
    assert response.status_code == 422
    body = response.text
    assert "Traceback" not in body
    assert "sqlalchemy" not in body.lower()
    assert "DATABASE_URL" not in body


def test_health_check_returns_ok(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


# --- Security: no user input is ever reflected into a /chat response ---


def test_chat_response_never_reflects_raw_user_input(client):
    payload = "<script>alert(document.cookie)</script>"
    response = client.post("/chat", json={"message": payload})
    assert response.status_code == 200
    reply = response.json()["response"]
    # By design, decide() only ever returns FALLBACK_RESPONSE or one of the
    # 10 canned intent responses -- the guest's raw text is never echoed
    # back, so there is nothing for a script payload to be reflected into.
    assert "<script>" not in reply
    assert reply in RESPONSE_TEXTS or reply == FALLBACK_RESPONSE


# --- Security: SQL-injection-style input has no special path to the DB ---


def test_sql_injection_style_message_is_handled_like_any_other_text(client):
    session = SessionLocal()
    try:
        before = session.query(Intent).count()
    finally:
        session.close()

    payload = "'; DROP TABLE intents; --"
    response = client.post("/chat", json={"message": payload})
    assert response.status_code == 200

    session = SessionLocal()
    try:
        after = session.query(Intent).count()
    finally:
        session.close()
    assert after == before == 10


# --- Security: rate limiter does not trust X-Forwarded-For ---


def test_rate_limiter_ignores_x_forwarded_for_header(client, monkeypatch):
    monkeypatch.setattr(config, "RATE_LIMIT_MAX_REQUESTS", 2)
    monkeypatch.setattr(config, "RATE_LIMIT_WINDOW_SECONDS", 60)

    # Two requests claiming to be from different clients via a spoofed
    # X-Forwarded-For header. The limiter keys on request.client.host
    # (TestClient's fixed test IP), not any header, so both still count
    # against the same bucket -- this is why the header can't be used to
    # bypass the limit, and also why this app is not reverse-proxy-aware
    # (see README "Reliability & limits" and PHASE_8B1 Section 6).
    client.post("/chat", json={"message": "Hello"}, headers={"X-Forwarded-For": "1.1.1.1"})
    client.post("/chat", json={"message": "Hello"}, headers={"X-Forwarded-For": "2.2.2.2"})
    response = client.post(
        "/chat", json={"message": "Hello"}, headers={"X-Forwarded-For": "3.3.3.3"}
    )
    assert response.status_code == 429


# --- Security: no CORS policy is granted to a cross-origin caller ---


def test_no_cors_headers_on_cross_origin_preflight(client):
    response = client.options(
        "/chat",
        headers={
            "Origin": "https://evil.example",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert "access-control-allow-origin" not in {k.lower() for k in response.headers}
