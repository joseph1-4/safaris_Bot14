import pytest

from app.database.connection import SessionLocal
from app.database.queries import get_all_intents
from app.database.seed import KNOWLEDGE_BASE, seed_knowledge_base


@pytest.fixture(scope="module", autouse=True)
def seeded_db():
    seed_knowledge_base()
    yield


@pytest.fixture
def session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def test_seeds_all_ten_intents(session):
    intents = get_all_intents(session)
    assert len(intents) == 10
    assert {intent.code for intent in intents} == {
        entry["code"] for entry in KNOWLEDGE_BASE
    }


def test_room_pricing_keyword_weights(session):
    intents = get_all_intents(session)
    room_pricing = next(i for i in intents if i.code == "INT03")
    weights = {kw.text: kw.weight for kw in room_pricing.keywords}
    assert weights["price"] == 3
    assert weights["cost"] == 3
    assert weights["how much"] == 3
    assert weights["room"] == 1


def test_greeting_response_matches_spec(session):
    intents = get_all_intents(session)
    greeting = next(i for i in intents if i.code == "INT01")
    assert greeting.response == "Welcome to SafariBot! How can I help you?"


def test_seeding_is_idempotent(session):
    seed_knowledge_base()
    intents = get_all_intents(session)
    assert len(intents) == 10
