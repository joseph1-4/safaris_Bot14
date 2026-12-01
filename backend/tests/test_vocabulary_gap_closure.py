"""Phase 8B.2 gap closure, implemented after explicit approval ("Approve
8B.3, add gaps"): two small, reviewed vocabulary additions to seed.py,
each mirroring an existing keyword's weight/intent placement rather than
inventing a new scoring rule. No intent codes, existing keyword weights,
or response text were changed -- see PHASE_8B2_LANGUAGE_QA_REPORT.md
Section 4 for the gaps these close.

Every addition gets a positive test (it now resolves correctly) and a
negative/false-positive guard (it doesn't accidentally match where it
shouldn't), per the brief's own rule for normalization/vocabulary changes.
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


def _matches(session, message):  # noqa: F811
    keywords = get_active_keyword_entries(session)
    return extract_keyword_matches(normalize(message), keywords)


def _reply(session, message):  # noqa: F811
    return decide(_matches(session, message))


# --- "chumba" (Kiswahili for "room"), added to INT03 mirroring "room" ---


def test_chumba_alone_resolves_to_pricing(session):  # noqa: F811
    assert _reply(session, "Nataka chumba") == RESPONSE_BY_CODE["INT03"]


def test_chumba_is_now_recognized_alongside_a_stronger_greeting(session):  # noqa: F811
    # Before this gap closure, "chumba" was invisible to the matcher; this
    # message resolved to INT01 on "hujambo" alone (see
    # test_phase8b2_language_qa.py). It still does -- hujambo(3) > chumba(1)
    # -- but chumba must now actually be recognized as a keyword match,
    # not silently dropped.
    matches = _matches(session, "Hujambo, naweza kupata chumba?")
    assert {m.intent_code for m in matches} == {"INT01", "INT03"}
    assert decide(matches) == RESPONSE_BY_CODE["INT01"]


def test_chumba_does_not_falsely_match_unrelated_intents(session):  # noqa: F811
    matches = _matches(session, "chumba")
    assert {m.intent_code for m in matches} == {"INT03"}


# --- "yo" / "sup" casual English greetings, added to INT01 at "hi" weight ---


def test_yo_alone_resolves_to_greeting(session):  # noqa: F811
    assert _reply(session, "yo") == RESPONSE_BY_CODE["INT01"]


def test_sup_alone_resolves_to_greeting(session):  # noqa: F811
    assert _reply(session, "sup") == RESPONSE_BY_CODE["INT01"]


def test_the_originally_failing_casual_greeting_now_resolves(session):  # noqa: F811
    # This exact message was documented as a fallback (a real gap, not a
    # bug) in test_phase8b2_language_qa.py before this closure.
    assert _reply(session, "yo, what's good") == RESPONSE_BY_CODE["INT01"]


def test_yo_does_not_match_inside_an_unrelated_word(session):  # noqa: F811
    # Whole-token matching (not substring) means "yo" must not match
    # inside "yoga" -- same guard class as the Phase 4 "see you"/"see
    # your" test.
    matches = _matches(session, "I do yoga every morning")
    assert matches == []


def test_sup_does_not_match_inside_an_unrelated_word(session):  # noqa: F811
    matches = _matches(session, "I had soup for lunch")
    assert matches == []
