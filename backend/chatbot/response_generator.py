import logging

from .decision_engine import decide
from .intent_recognition import KeywordEntry, extract_keyword_matches
from .preprocessing import normalize

logger = logging.getLogger(__name__)


def generate_response(message: str, keywords: list[KeywordEntry]) -> str:
    normalized = normalize(message)
    matches = extract_keyword_matches(normalized, keywords)
    response = decide(matches)
    # Keep the guest's original wording alongside the normalized form in the
    # log, not just the normalized one, so a recognition gap (e.g. a plural
    # that doesn't resolve) can be diagnosed from the logs without having to
    # reproduce it first.
    logger.debug(
        "chat message=%r normalized=%r matched_intents=%s response=%r",
        message,
        normalized,
        sorted({match.intent_code for match in matches}),
        response,
    )
    return response
