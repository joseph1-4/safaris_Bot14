"""Phase 8A: a guest shouldn't need to know the exact singular/plural form
seeded in the knowledge base. These tests prove singular and plural (and
one Kiswahili loanword) phrasings of the same question resolve to the same
intent and the same final response, through the real DB-backed pipeline --
not just the unit-level normalize() checks in test_preprocessing.py.
"""

import pytest

from app.database.queries import get_active_keyword_entries
from app.database.seed import KNOWLEDGE_BASE, seed_knowledge_base
from chatbot.decision_engine import decide
from chatbot.intent_recognition import extract_keyword_matches
from chatbot.preprocessing import normalize
from tests.test_knowledge_base import session  # noqa: F401 -- reuse fixture

RESPONSE_BY_CODE = {entry["code"]: entry["response"] for entry in KNOWLEDGE_BASE}


@pytest.fixture(scope="module", autouse=True)
def seeded_db():
    seed_knowledge_base()
    yield


# (singular phrasing, plural/alternate phrasing, expected intent code)
# "Do you have a room?"/"...rooms?" is deliberately not here -- Phase 8B.7
# made "room" match two intents, so it needs its own test below, not this
# single-expected-code shape.
SINGULAR_PLURAL_PAIRS = [
    ("What attraction is nearby?", "What attractions are nearby?", "INT05"),
    ("What is the price?", "What are the prices?", "INT03"),
    ("Is there a hotel nearby?", "Are there any hotels nearby?", "INT02"),
    ("Can I use the airport taxi?", "Can I use the airport taxis?", "INT07"),
    ("What is your email?", "What are your emails?", "INT09"),
    # Reverse direction: the seeded keyword is plural ("facilities").
    ("Do you have a facility for meetings?", "Do you have facilities for meetings?", "INT06"),
]


@pytest.mark.parametrize("singular, plural, expected_code", SINGULAR_PLURAL_PAIRS)
def test_singular_and_plural_resolve_to_the_same_intent(
    session, singular, plural, expected_code  # noqa: F811
):
    keywords = get_active_keyword_entries(session)

    singular_matches = extract_keyword_matches(normalize(singular), keywords)
    plural_matches = extract_keyword_matches(normalize(plural), keywords)

    assert {m.intent_code for m in singular_matches} == {expected_code}
    assert {m.intent_code for m in plural_matches} == {expected_code}


@pytest.mark.parametrize("singular, plural, expected_code", SINGULAR_PLURAL_PAIRS)
def test_singular_and_plural_produce_the_identical_final_response(
    session, singular, plural, expected_code  # noqa: F811
):
    keywords = get_active_keyword_entries(session)

    singular_reply = decide(extract_keyword_matches(normalize(singular), keywords))
    plural_reply = decide(extract_keyword_matches(normalize(plural), keywords))

    assert singular_reply == plural_reply == RESPONSE_BY_CODE[expected_code]


def test_room_question_now_resolves_to_accommodation_not_pricing(session):  # noqa: F811
    """Phase 8B.7 gap closure: "room" became a (weight 2) INT02 keyword
    alongside its existing (weight 1) INT03 one, so a bare "room"/"rooms"
    question -- no competing pricing word -- now resolves to Accommodation
    instead of Pricing. Singular and plural still agree with each other,
    which is this file's own point; they just agree on INT02 now."""
    keywords = get_active_keyword_entries(session)

    singular_matches = extract_keyword_matches(normalize("Do you have a room?"), keywords)
    plural_matches = extract_keyword_matches(normalize("Do you have any rooms?"), keywords)

    assert {m.intent_code for m in singular_matches} == {"INT02", "INT03"}
    assert {m.intent_code for m in plural_matches} == {"INT02", "INT03"}

    singular_reply = decide(singular_matches)
    plural_reply = decide(plural_matches)
    assert singular_reply == plural_reply == RESPONSE_BY_CODE["INT02"]


def test_kiswahili_hoteli_loanword_matches_english_hotel_keyword(session):  # noqa: F811
    keywords = get_active_keyword_entries(session)
    matches = extract_keyword_matches(normalize("Hoteli hii ina nini?"), keywords)
    assert {m.intent_code for m in matches} == {"INT02"}


def test_plural_correction_does_not_introduce_false_positive_matches(session):  # noqa: F811
    # A message with no real vocabulary in it, plus one unrelated word that
    # happens to end in "s", must still fall back -- the curated map must
    # not have turned some unrelated word into an accidental keyword match.
    keywords = get_active_keyword_entries(session)
    matches = extract_keyword_matches(normalize("The buses were late again"), keywords)
    assert matches == []
