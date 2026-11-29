from collections import defaultdict

from .intent_recognition import KeywordMatch

FALLBACK_RESPONSE = (
    "Sorry, I don't understand that question. Please ask me about "
    "accommodation, room prices, reservations, destinations, facilities, "
    "transport or payments."
)


def decide(matches: list[KeywordMatch]) -> str:
    """Sum each matched intent's keyword weights and return the response of
    whichever intent scored highest. Falls back if nothing matched, or if
    two or more intents are genuinely tied for the top score -- picking one
    of them would be a guess, not a decision."""
    if not matches:
        return FALLBACK_RESPONSE

    scores: dict[str, int] = defaultdict(int)
    responses: dict[str, str] = {}
    for match in matches:
        scores[match.intent_code] += match.weight
        responses[match.intent_code] = match.intent_response

    top_score = max(scores.values())
    leading_codes = [code for code, score in scores.items() if score == top_score]
    if len(leading_codes) > 1:
        return FALLBACK_RESPONSE

    return responses[leading_codes[0]]
