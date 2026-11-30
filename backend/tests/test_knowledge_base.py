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
    pricing = next(i for i in intents if i.code == "INT03")
    weights = {kw.text: kw.weight for kw in pricing.keywords}
    assert weights["price"] == 3
    assert weights["cost"] == 3
    assert weights["how much"] == 3
    assert weights["room"] == 1


def test_greeting_response_matches_spec(session):
    intents = get_all_intents(session)
    greeting = next(i for i in intents if i.code == "INT01")
    expected = next(entry["response"] for entry in KNOWLEDGE_BASE if entry["code"] == "INT01")
    assert greeting.response == expected


def test_seeding_is_idempotent(session):
    seed_knowledge_base()
    intents = get_all_intents(session)
    assert len(intents) == 10
    total_keywords = sum(len(intent.keywords) for intent in intents)
    assert total_keywords == sum(len(entry["keywords"]) for entry in KNOWLEDGE_BASE)


def test_int03_renamed_with_code_and_response_preserved(session):
    intents = get_all_intents(session)
    pricing = next(i for i in intents if i.code == "INT03")
    expected = next(entry["response"] for entry in KNOWLEDGE_BASE if entry["code"] == "INT03")
    assert pricing.name == "Pricing Inquiry"
    assert pricing.response == expected


def test_reseed_preserves_database_ids(session):
    pricing_before = next(i for i in get_all_intents(session) if i.code == "INT03")
    price_keyword_before = next(k for k in pricing_before.keywords if k.text == "price")
    intent_id, keyword_id = pricing_before.id, price_keyword_before.id

    seed_knowledge_base()

    pricing_after = next(i for i in get_all_intents(session) if i.code == "INT03")
    price_keyword_after = next(k for k in pricing_after.keywords if k.text == "price")
    assert pricing_after.id == intent_id
    assert price_keyword_after.id == keyword_id


def test_no_duplicate_keyword_rows_after_reseed(session):
    seed_knowledge_base()
    seed_knowledge_base()
    intents = get_all_intents(session)
    for intent in intents:
        texts = [kw.text for kw in intent.keywords]
        assert len(texts) == len(set(texts))


def test_phase3b_metadata_populated(session):
    intents = get_all_intents(session)
    all_keywords = [kw for intent in intents for kw in intent.keywords]
    assert all(kw.normalized_text for kw in all_keywords)
    assert all(kw.match_type in ("token", "phrase") for kw in all_keywords)
    assert all(kw.language in ("en", "sw", "mixed") for kw in all_keywords)
    assert all(kw.is_active is True for kw in all_keywords)

    wifi = next(kw for kw in all_keywords if kw.text == "wifi")
    assert wifi.normalized_text == "wifi"
    assert wifi.match_type == "token"

    how_much = next(kw for kw in all_keywords if kw.text == "how much")
    assert how_much.normalized_text == "how much"
    assert how_much.match_type == "phrase"
