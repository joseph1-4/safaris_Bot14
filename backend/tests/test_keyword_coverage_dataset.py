"""Phase 3B test dataset: does the Phase 3B vocabulary/normalization/schema
actually recognize the keywords and phrases it claims to -- independently
of intent recognition (Phase 4 isn't implemented yet, so there is no
decide()/extract_keywords() production matcher to call here).

`_keywords_hit` below is test-only scaffolding, not a production matcher:
it exists purely to prove the Phase 3B data (normalized_text, match_type)
is internally consistent. It deliberately checks phrases as a contiguous
token *subsequence* rather than a raw substring-in-string, because the
Phase 3 audit's "avoid false matches from unrestricted substring matching"
concern is real -- `"see you" in "i see your friend"` is True even though
no one said "see you", since "see you" is literally the first 7 characters
of "see your". Token-subsequence matching avoids that.
"""

import pytest

from app.database.queries import get_all_intents
from app.database.seed import seed_knowledge_base
from chatbot.preprocessing import normalize
from tests.test_knowledge_base import session  # noqa: F401 -- reuse fixture


@pytest.fixture(scope="module", autouse=True)
def seeded_db():
    seed_knowledge_base()
    yield


def _keywords_hit(normalized_message: str, intents) -> set[str]:
    tokens = normalized_message.split()
    hit_codes = set()
    for intent in intents:
        for kw in intent.keywords:
            if not kw.is_active:
                continue
            kw_tokens = kw.normalized_text.split()
            n = len(kw_tokens)
            if any(tokens[i : i + n] == kw_tokens for i in range(len(tokens) - n + 1)):
                hit_codes.add(intent.code)
                break
    return hit_codes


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
    ("Bei ya room ni kiasi gani?", {"INT03"}),
    ("Habari, bei gani kwa chumba?", {"INT01", "INT03"}),
    # --- misspellings corrected by normalize() ---
    ("I need accomodation for two nights", {"INT02"}),
    ("I want to make a reservetion", {"INT04"}),
    ("Is there a resturant nearby?", {"INT06"}),
    # --- multi-intent ---
    ("How much is a swimming pool?", {"INT03", "INT06"}),
    ("I want to book a room", {"INT03", "INT04"}),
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
    # keyword is singular "attraction"; no stemming/plural matching yet
    ("What attractions do you have?", set()),
]


@pytest.mark.parametrize("message, expected_codes", TEST_DATASET)
def test_keyword_coverage(session, message, expected_codes):  # noqa: F811
    intents = get_all_intents(session)
    normalized = normalize(message)
    assert _keywords_hit(normalized, intents) == expected_codes
