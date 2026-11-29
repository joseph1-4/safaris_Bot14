from .intent_recognition import KeywordMatch

FALLBACK_RESPONSE = (
    "Sorry, I don't understand that question. Please ask me about "
    "accommodation, room prices, reservations, destinations, facilities, "
    "transport or payments."
)


def decide(matches: list[KeywordMatch]) -> str:
    # Phase 4 only finds which keywords matched; weighing them against each
    # other to pick one intent's response is Phase 5.
    return FALLBACK_RESPONSE
