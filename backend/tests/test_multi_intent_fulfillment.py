"""Phase 8B.6: multi-intent recognition and response.

Approved design: decide() now appends a second (or third) intent's
response when that intent's matched keywords are both decisive (weight >=
DECISIVE_WEIGHT) and not swamped by the top score (score >
SECONDARY_SCORE_RATIO * top_score) -- see decision_engine.py for the exact
rule, and why a plain "weight >= 2" threshold alone was rejected (it fired
on incidental vocabulary overlap, e.g. "book" in "Can I book a taxi to the
airport?", which test_decision_scoring.py and test_keyword_coverage_dataset.py
already document as single-intent by design). Tie-handling for the top
score is unchanged -- a genuine tie still falls back, however decisive the
tied keywords are (test_decision_engine.py::test_decide_falls_back_on_a_genuine_tie).

This file is the dataset that measures the brief's own acceptance bar:
fulfil at least 90% of the intents actually expressed in a message, across
a labeled set of genuinely multi-intent guest messages -- each entry's
scores were hand-checked against seed.py and confirmed against the real
seeded DB before being written here, not guessed.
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


def _reply(session, message):  # noqa: F811
    keywords = get_active_keyword_entries(session)
    matches = extract_keyword_matches(normalize(message), keywords)
    return decide(matches)


# (message, expected intent codes, primary first). Every message here
# genuinely raises more than one topic -- this is the labeled ground truth
# the 90% fulfillment bar is measured against.
MULTI_INTENT_DATASET = [
    # price(3) vs gym(2) -- 2/3
    ("What's the price, and do you have a gym?", ("INT03", "INT06")),
    # email(3) vs restaurant(2) -- 2/3
    ("Is there a restaurant, and what's your email?", ("INT09", "INT06")),
    # cost(3) vs parking(2) -- 2/3
    ("Do you have parking, and what's the cost?", ("INT03", "INT06")),
    # airport(3)+shuttle(2)=5 vs cost(3) -- 3/5
    ("What's the cost, and is there an airport shuttle?", ("INT07", "INT03")),
    # pay(2)+card(2)=4 vs price(3) -- 3/4
    ("Can I pay by card, and what's the price?", ("INT08", "INT03")),
    # taxi(3) vs gym(2) -- 2/3
    ("Is there a gym, and can I get a taxi?", ("INT07", "INT06")),
    # email(3) vs wifi(2) -- 2/3
    ("What's your email, and do you have Wi-Fi?", ("INT09", "INT06")),
    # reserve(3) vs room(2, INT02 -- Phase 8B.7) vs gym(2) -- 2/3 each
    ("I want to reserve a room and check the gym", ("INT04", "INT02", "INT06")),
    # book(2)+book a room(2)=4 vs taxi(3) -- 3/4, vs email(3) -- 3/4
    (
        "I want to book a room, arrange a taxi, and get your email",
        ("INT04", "INT07", "INT09"),
    ),
]


@pytest.mark.parametrize("message, expected_codes", MULTI_INTENT_DATASET)
def test_multi_intent_message_resolves_to_the_exact_combined_response(
    session, message, expected_codes  # noqa: F811
):
    expected = " ".join(RESPONSE_BY_CODE[code] for code in expected_codes)
    assert _reply(session, message) == expected


def test_multi_intent_fulfillment_rate_meets_the_90_percent_bar(session):  # noqa: F811
    """The brief's own acceptance bar: at least 90% of the intents actually
    expressed across this labeled dataset must show up in the reply."""
    total_expected = 0
    total_fulfilled = 0
    for message, expected_codes in MULTI_INTENT_DATASET:
        reply = _reply(session, message)
        total_expected += len(expected_codes)
        total_fulfilled += sum(1 for code in expected_codes if RESPONSE_BY_CODE[code] in reply)

    fulfillment_rate = total_fulfilled / total_expected
    assert fulfillment_rate >= 0.9, (
        f"only {total_fulfilled}/{total_expected} expressed intents were "
        f"fulfilled ({fulfillment_rate:.0%})"
    )
