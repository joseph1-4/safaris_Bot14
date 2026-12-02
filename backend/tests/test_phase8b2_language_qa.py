"""Phase 8B.2: Functional and Language QA.

New guest-phrasing scenarios not covered by the Phase 1-8A suite (see
PHASE_8B1_QA_BASELINE_REPORT.md, Section 4), run against the real
normalize -> extract_keyword_matches -> decide pipeline, the same way
test_decision_scoring.py and test_plural_normalization.py already do.
No intent codes, keyword weights, or scoring rules were changed to
produce these results -- every expectation below was verified against
the live /chat endpoint before being written here.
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


def _reply(session, message):  # noqa: F811
    keywords = get_active_keyword_entries(session)
    matches = extract_keyword_matches(normalize(message), keywords)
    return decide(matches)


# (message, expected intent code, or None for the fallback response)
CONVERSATIONAL_AND_MIXED_DATASET = [
    # Originally documented as a fallback (a real coverage gap, see
    # Section 9 item 12 of the 8B.1 report) -- closed in
    # test_vocabulary_gap_closure.py by adding "yo" as a greeting keyword,
    # so this now resolves to INT01 instead of falling back.
    ("yo, what's good", "INT01"),
    # casual Kiswahili closing -- only "asante" is seeded; "sawa"/"msaada" are
    # not, and asante alone is decisive (no competing intent).
    ("sawa, asante kwa msaada", "INT10"),
    # natural phrasing, no exact seeded phrase: INT03 room(1)+rate(2)=3 is
    # still the clear top score, but Phase 8B.7 also made "room" a weight-2
    # INT02 keyword, decisive and within SECONDARY_SCORE_RATIO of 3 -- so
    # this is now a blessed multi-intent reply, not INT03 alone.
    ("Can I get a discount on the room rate?", ("INT03", "INT02")),
    # "breakfast"/"suite" aren't keywords; "price"(3) alone is decisive.
    ("Is breakfast included in the suite price?", "INT03"),
    # code-switched guest phrasing; "pool" alone isn't seeded (only the
    # phrase "swimming pool" is), so only gym(2) matches.
    ("Mko na gym na pool?", "INT06"),
    # natural Kiswahili payment question: lipa(2) + mpesa(3) = 5, decisive.
    ("Nataka kulipa kwa mpesa, inawezekana?", "INT08"),
    ("Could you tell me where I could go sightseeing around here?", "INT05"),
    # gari(1, sw) + uwanja wa ndege(3, sw) = 4, decisive.
    ("Nina haja ya gari kunipeleka uwanja wa ndege", "INT07"),
    # "chumba" (Kiswahili for "room") is not seeded -- only "hujambo"(3)
    # matches, so this resolves to the greeting rather than accommodation.
    # Documents a real vocabulary gap (Section 9/10), not a bug.
    ("Hujambo, naweza kupata chumba?", "INT01"),
    # a second, independent genuine-tie pair (number=1 vs visit=1), proving
    # tie-handling isn't a one-off fluke tied to the Kiswahili "hoteli" case.
    ("Can I get your number, I want to visit?", None),
    # misspelling corrections verified end-to-end (not just unit-level).
    ("I want to make a bokking for next week", "INT04"),
    # Phase 8B.6 multi-intent: airport(3, INT07) is still the clear top
    # score, but accommodation(2, INT02) is now a decisive secondary match
    # (more than half of the top score, see decision_engine.SECONDARY_SCORE_RATIO)
    # rather than incidental vocabulary overlap -- the guest is plausibly
    # asking about both. Response is both intents' text, primary first.
    ("Looking for acommodation near the airport", ("INT07", "INT02")),
]


@pytest.mark.parametrize("message, expected_code", CONVERSATIONAL_AND_MIXED_DATASET)
def test_conversational_and_mixed_language_scenarios(session, message, expected_code):  # noqa: F811
    if expected_code is None:
        expected = FALLBACK_RESPONSE
    elif isinstance(expected_code, tuple):
        expected = " ".join(RESPONSE_BY_CODE[code] for code in expected_code)
    else:
        expected = RESPONSE_BY_CODE[expected_code]
    assert _reply(session, message) == expected


def test_repeated_keyword_occurrences_do_not_inflate_the_score(session):  # noqa: F811
    """Scoring verification: extract_keyword_matches() checks whether a
    keyword is present at all, not how many times -- so repeating it must
    not change the outcome. This is the actual, verified scoring spec, not
    an assumption."""
    once = _reply(session, "price")
    many = _reply(session, "price price price price")
    assert once == many == RESPONSE_BY_CODE["INT03"]


def test_weight_aggregation_sums_distinct_keywords_of_one_intent(session):  # noqa: F811
    # price(3) + room(1) + rate(2) = 6, all INT03, nothing else matches.
    assert _reply(session, "price room rate") == RESPONSE_BY_CODE["INT03"]


def test_keyword_matching_has_no_semantic_understanding_by_design(session):  # noqa: F811
    """Documents an inherent, accepted limitation of pure keyword-weighted
    matching (not a bug, and not something Phase 8B.2 is authorized to fix
    by adding NLP/semantics): a sentence that merely mentions a keyword
    confidently resolves to that intent even when the guest isn't actually
    asking about it. Pinning this down means a future change can't silently
    alter it without a reviewer noticing."""
    assert _reply(
        session, "I watched a movie about a hotel that had a huge fire"
    ) == RESPONSE_BY_CODE["INT02"]
    assert _reply(
        session, "My taxi driver recommended this hotel"
    ) == RESPONSE_BY_CODE["INT07"]  # taxi(3) > hotel(1)
