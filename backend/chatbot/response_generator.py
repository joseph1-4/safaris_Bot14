from .decision_engine import decide
from .intent_recognition import KeywordEntry, extract_keyword_matches
from .preprocessing import normalize


def generate_response(message: str, keywords: list[KeywordEntry]) -> str:
    normalized = normalize(message)
    matches = extract_keyword_matches(normalized, keywords)
    return decide(matches)
