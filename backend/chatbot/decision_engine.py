from collections import defaultdict

from .intent_recognition import KeywordMatch

FALLBACK_RESPONSE = (
    "I'm sorry, I don't have that information just yet. I'm happy to help "
    "with accommodation, room prices, reservations, destinations, "
    "facilities, transport or payments -- please ask me about any of those."
)

# A matched keyword at this weight or above is specific enough to one
# intent (seed.py's own weight scale: 2 = "fairly specific", vs. 1 =
# generic/shared across intents) to be worth counting toward a second
# response at all. On its own it's not enough -- see SECONDARY_SCORE_RATIO.
DECISIVE_WEIGHT = 2

# A secondary intent only gets its own response appended if its score is
# more than this fraction of the top score. Below that, it's treated as
# incidental vocabulary overlap (e.g. "book" in "book a taxi") rather than
# a second topic the guest actually asked about -- same standard the
# existing single-intent regression dataset already applies when it calls
# a lopsided match "one clearly outweighs the other" (test_decision_scoring.py).
SECONDARY_SCORE_RATIO = 0.5


def decide(matches: list[KeywordMatch]) -> str:
    """Sum each matched intent's keyword weights. The top-scoring intent
    always answers; if nothing else comes close, that's the whole reply, same
    as before this phase. An intent whose score is both decisively matched
    (see DECISIVE_WEIGHT) and not swamped by the top score (see
    SECONDARY_SCORE_RATIO) gets its response appended too, highest-scoring
    first, so a message that genuinely raises more than one topic gets more
    than one answer. Falls back if nothing matched, or if two or more
    intents are genuinely tied for the top score -- picking one of them
    would still be a guess, not a decision, no matter how decisive the tied
    keywords are."""
    if not matches:
        return FALLBACK_RESPONSE

    scores: dict[str, int] = defaultdict(int)
    responses: dict[str, str] = {}
    decisive: set[str] = set()
    for match in matches:
        scores[match.intent_code] += match.weight
        responses[match.intent_code] = match.intent_response
        if match.weight >= DECISIVE_WEIGHT:
            decisive.add(match.intent_code)

    top_score = max(scores.values())
    leading_codes = [code for code, score in scores.items() if score == top_score]
    if len(leading_codes) > 1:
        return FALLBACK_RESPONSE

    primary_code = leading_codes[0]
    secondary_codes = sorted(
        (
            code
            for code in scores
            if code != primary_code
            and code in decisive
            and scores[code] > top_score * SECONDARY_SCORE_RATIO
        ),
        key=lambda code: (-scores[code], code),
    )

    return " ".join(responses[code] for code in [primary_code, *secondary_codes])
