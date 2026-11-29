"""End-to-end Phase 5 test: real message -> real DB vocabulary -> real
decide() -> the exact response text a /chat caller would see. Scores are
hand-computed from the Phase 3B seed.py weights and checked against the
real database to prove the bot's actual behaviour, not just the matcher.
"""

import pytest

from app.database.queries import get_active_keyword_entries
from app.database.seed import KNOWLEDGE_BASE, seed_knowledge_base
from chatbot.decision_engine import FALLBACK_RESPONSE, decide
from chatbot.intent_recognition import extract_keyword_matches
from chatbot.preprocessing import normalize
from tests.test_knowledge_base import session  # noqa: F401 -- reuse fixture

RESPONSE_BY_CODE = {entry["code"]: entry["response"] for entry in KNOWLEDGE_BASE}


@pytest.fixture(scope="module", autouse=True)
def seeded_db():
    seed_knowledge_base()
    yield


# (message, expected intent code, or None for the fallback response)
SCORING_DATASET = [
    # single intent, decisive
    ("Hello", "INT01"),
    ("Do you have Wi-Fi?", "INT06"),
    ("What is your contact phone number?", "INT09"),
    ("I need accomodation for two nights", "INT02"),  # misspelling, corrected
    ("Asante sana, kwaheri!", "INT10"),
    ("Can I pay by card or cash?", "INT08"),
    ("What tourist attraction can I visit?", "INT05"),
    ("Naweza lipa kwa card?", "INT08"),
    ("Bei ya room ni kiasi gani?", "INT03"),
    # multi-intent, but one clearly outweighs the other
    ("Is the hotel price expensive?", "INT03"),  # hotel(1) vs price(3)
    ("I want to book a room", "INT04"),  # book(2)+book a room(2)=4 vs room(1)
    ("Can I book a taxi to the airport?", "INT07"),  # book(2) vs taxi(3)+airport(3)=6
    ("Habari, bei gani kwa chumba?", "INT03"),  # habari(3) vs bei(3)+bei gani(3)=6
    # genuine ties -- must fall back rather than guess
    ("How much is a swimming pool?", None),  # how much(3) == swimming pool(3)
    ("Can you suggest places to visit near the lodge?", None),  # lodge(3) == places to visit(2)+visit(1)
    # no vocabulary matched at all
    ("The weather is nice today", None),
    ("I will see your friend tomorrow", None),
]


@pytest.mark.parametrize("message, expected_code", SCORING_DATASET)
def test_decide_returns_expected_response(session, message, expected_code):  # noqa: F811
    keywords = get_active_keyword_entries(session)
    normalized = normalize(message)
    matches = extract_keyword_matches(normalized, keywords)
    reply = decide(matches)

    expected = FALLBACK_RESPONSE if expected_code is None else RESPONSE_BY_CODE[expected_code]
    assert reply == expected
