from chatbot.decision_engine import FALLBACK_RESPONSE, decide
from chatbot.intent_recognition import KeywordMatch


def test_decide_returns_fallback_with_no_matches():
    assert decide([]) == FALLBACK_RESPONSE


def test_decide_returns_fallback_even_with_matches():
    # Phase 4 only finds matches; scoring them into a chosen intent is
    # Phase 5, so decide() still always returns the fallback for now.
    matches = [KeywordMatch("INT06", "wifi", 2)]
    assert decide(matches) == FALLBACK_RESPONSE
