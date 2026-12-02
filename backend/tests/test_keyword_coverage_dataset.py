"""Bilingual keyword-recognition dataset, exercising the real Phase 4
extract_keyword_matches() (not a test-only stand-in) against the real
seeded vocabulary, through the same get_active_keyword_entries() the
FastAPI /chat route uses.
"""

import pytest

from app.database.queries import get_active_keyword_entries
from app.database.seed import seed_knowledge_base
from chatbot.intent_recognition import extract_keyword_matches
from chatbot.preprocessing import normalize
from tests.test_knowledge_base import session  # noqa: F401 -- reuse fixture


@pytest.fixture(scope="module", autouse=True)
def seeded_db():
    seed_knowledge_base()
    yield


# (message, expected intent codes). Empty set = no intent should fire.
TEST_DATASET = [
    # --- positive, single intent, English ---
    ("Hello", {"INT01"}),
    ("Hi there!", {"INT01"}),
    ("Do you have Wi-Fi?", {"INT06"}),
    ("What is the wifi password", {"INT06"}),
    ("Is there a swimming pool and gym?", {"INT06"}),
    ("What is at the restaurant and bar?", {"INT06"}),
    ("Is parking available?", {"INT06"}),
    ("Do you have a guest house nearby?", {"INT02"}),
    ("What is your contact phone number?", {"INT09"}),
    ("Can I get your email address?", {"INT09"}),
    ("Can you arrange an airport pick up?", {"INT07"}),
    ("Can I pay by card or cash?", {"INT08"}),
    ("Do you accept mpesa or mobile money?", {"INT08"}),
    ("Thank you, bye!", {"INT10"}),
    ("What tourist attraction can I visit?", {"INT05"}),
    # --- positive, single intent, Kiswahili ---
    ("Habari", {"INT01"}),
    ("Nataka weka nafasi", {"INT04"}),
    ("Naweza lipa kwa card?", {"INT08"}),
    ("Naweza piga simu kwa namba gani?", {"INT09"}),
    ("Asante sana, kwaheri!", {"INT10"}),
    # --- phrase matching (multi-word keywords) ---
    ("Good morning, how are you?", {"INT01"}),
    ("Goodbye, see you soon!", {"INT10"}),
    ("How do I get a taxi or shuttle to the airport?", {"INT07"}),
    ("Ninahitaji usafiri kwenda uwanja wa ndege", {"INT07"}),
    # --- mixed-language phrases ---
    # Phase 8B.7: "room" is now also an INT02 keyword (see seed.py), so this
    # matches both Pricing (bei/kiasi gani) and Accommodation (room).
    ("Bei ya room ni kiasi gani?", {"INT02", "INT03"}),
    ("Habari, bei gani kwa chumba?", {"INT01", "INT03"}),
    # --- misspellings corrected by normalize() ---
    ("I need accomodation for two nights", {"INT02"}),
    ("I want to make a reservetion", {"INT04"}),
    ("Is there a resturant nearby?", {"INT06"}),
    # --- multi-intent ---
    ("How much is a swimming pool?", {"INT03", "INT06"}),
    # Phase 8B.7: "room" now also matches INT02, alongside INT03 (room) and
    # INT04 (book/book a room).
    ("I want to book a room", {"INT02", "INT03", "INT04"}),
    ("Can I book a taxi to the airport?", {"INT04", "INT07"}),
    ("Can you suggest places to visit near the lodge?", {"INT02", "INT05"}),
    # --- ambiguous (two intents legitimately share a word) ---
    ("Is the hotel price expensive?", {"INT02", "INT03"}),
    # --- negative: no knowledge-base vocabulary at all ---
    ("The weather is nice today", set()),
    ("Can you tell me a joke?", set()),
    # --- negative: guards against false positives ---
    # "see you" must not fire on "see your" (no unrestricted substring match)
    ("I will see your friend tomorrow", set()),
    # Phase 8A: "attractions" is corrected to the seeded singular
    # "attraction" by the curated plural map (see test_plural_normalization.py).
    ("What attractions do you have?", {"INT05"}),
]


@pytest.mark.parametrize("message, expected_codes", TEST_DATASET)
def test_keyword_coverage(session, message, expected_codes):  # noqa: F811
    keywords = get_active_keyword_entries(session)
    normalized = normalize(message)
    matches = extract_keyword_matches(normalized, keywords)
    assert {m.intent_code for m in matches} == expected_codes
