FALLBACK_RESPONSE = (
    "Sorry, I don't understand that question. Please ask me about "
    "accommodation, room prices, reservations, destinations, facilities, "
    "transport or payments."
)


def decide(keywords: list[str]) -> str:
    # Weighted keyword scoring against the knowledge base lands in Phase 5.
    return FALLBACK_RESPONSE
