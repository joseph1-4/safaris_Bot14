from .decision_engine import decide
from .intent_recognition import extract_keywords
from .preprocessing import normalize


def generate_response(message: str) -> str:
    normalized = normalize(message)
    keywords = extract_keywords(normalized)
    return decide(keywords)
