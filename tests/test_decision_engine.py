from chatbot.decision_engine import FALLBACK_RESPONSE, decide


def test_decide_returns_fallback_for_unscored_keywords():
    assert decide(["random", "words"]) == FALLBACK_RESPONSE
