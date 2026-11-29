from sqlalchemy.orm import Session, joinedload

from app.database.models import Intent


def get_all_intents(session: Session) -> list[Intent]:
    return session.query(Intent).options(joinedload(Intent.keywords)).all()
