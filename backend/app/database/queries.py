from sqlalchemy.orm import Session, joinedload

from app.database.models import Intent
from chatbot.intent_recognition import KeywordEntry


def get_all_intents(session: Session) -> list[Intent]:
    return session.query(Intent).options(joinedload(Intent.keywords)).all()


def get_active_keyword_entries(session: Session) -> list[KeywordEntry]:
    """The active keyword vocabulary, as chatbot/intent_recognition.py needs
    it -- loaded here so that module stays database-agnostic."""
    return [
        KeywordEntry(
            intent_code=intent.code,
            text=keyword.text,
            normalized_text=keyword.normalized_text,
            weight=keyword.weight,
            intent_response=intent.response,
        )
        for intent in get_all_intents(session)
        for keyword in intent.keywords
        if keyword.is_active
    ]
