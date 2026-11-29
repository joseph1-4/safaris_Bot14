from chatbot.decision_engine import FALLBACK_RESPONSE, decide
from chatbot.intent_recognition import KeywordMatch


def test_decide_returns_fallback_with_no_matches():
    assert decide([]) == FALLBACK_RESPONSE


def test_decide_returns_the_matched_intents_response():
    matches = [KeywordMatch("INT06", "wifi", 2, "Facilities response")]
    assert decide(matches) == "Facilities response"


def test_decide_sums_weights_across_keywords_of_the_same_intent():
    matches = [
        KeywordMatch("INT04", "book", 2, "Reservation response"),
        KeywordMatch("INT04", "book a room", 2, "Reservation response"),
        KeywordMatch("INT03", "room", 1, "Pricing response"),
    ]
    # INT04 scores 2 + 2 = 4, INT03 scores 1 -- INT04 should win clearly.
    assert decide(matches) == "Reservation response"


def test_decide_picks_the_highest_scoring_intent_not_the_first_seen():
    matches = [
        KeywordMatch("INT02", "hotel", 1, "Accommodation response"),
        KeywordMatch("INT03", "price", 3, "Pricing response"),
    ]
    assert decide(matches) == "Pricing response"


def test_decide_falls_back_on_a_genuine_tie():
    # Two intents tied for the top score -- picking one would be a guess.
    matches = [
        KeywordMatch("INT03", "how much", 3, "Pricing response"),
        KeywordMatch("INT06", "swimming pool", 3, "Facilities response"),
    ]
    assert decide(matches) == FALLBACK_RESPONSE
