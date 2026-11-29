"""Phase 4: find which knowledge-base keywords/phrases appear in a message.

Deliberately does not score or pick an intent -- that's decision_engine.py
(Phase 5). This module only answers "which active keywords were found",
given the normalized message and the active keyword vocabulary (loaded
from the database by app/database/queries.py, kept out of this module so
chatbot/ stays free of a direct database dependency, same as before).
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class KeywordEntry:
    """One active keyword/phrase from the knowledge base, as recognition needs it."""

    intent_code: str
    text: str
    normalized_text: str
    weight: int
    intent_response: str


@dataclass(frozen=True)
class KeywordMatch:
    """One keyword found in a message, with enough context for Phase 5 scoring."""

    intent_code: str
    keyword_text: str
    weight: int
    intent_response: str


def extract_keywords(normalized_text: str) -> list[str]:
    return normalized_text.split()


def extract_keyword_matches(
    normalized_text: str, keywords: list[KeywordEntry]
) -> list[KeywordMatch]:
    """Find every keyword/phrase present in normalized_text as a contiguous
    run of whole tokens -- never a raw substring, so a phrase like "see you"
    can't match inside "see your" (its first 7 characters)."""
    tokens = extract_keywords(normalized_text)
    matches = []
    for entry in keywords:
        keyword_tokens = entry.normalized_text.split()
        span = len(keyword_tokens)
        if any(
            tokens[i : i + span] == keyword_tokens
            for i in range(len(tokens) - span + 1)
        ):
            matches.append(
                KeywordMatch(
                    intent_code=entry.intent_code,
                    keyword_text=entry.text,
                    weight=entry.weight,
                    intent_response=entry.intent_response,
                )
            )
    return matches
