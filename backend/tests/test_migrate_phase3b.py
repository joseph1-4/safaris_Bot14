from sqlalchemy import inspect

from app.database.connection import SessionLocal, engine
from app.database.migrate_phase3b import migrate
from app.database.models import Keyword
from app.database.seed import seed_knowledge_base


def test_migration_adds_expected_columns():
    migrate()
    columns = {col["name"] for col in inspect(engine).get_columns("keywords")}
    assert {"normalized_text", "match_type", "language", "is_active"} <= columns


def test_migration_is_idempotent():
    migrate()
    migrate()  # must not raise (IF NOT EXISTS) and must not duplicate columns
    columns = [col["name"] for col in inspect(engine).get_columns("keywords")]
    assert len(columns) == len(set(columns))


def test_migration_backfills_without_touching_core_fields():
    seed_knowledge_base()
    session = SessionLocal()
    try:
        before = {
            kw.id: (kw.intent_id, kw.text, kw.weight) for kw in session.query(Keyword).all()
        }
    finally:
        session.close()

    migrate()

    session = SessionLocal()
    try:
        keywords = session.query(Keyword).all()
        after = {kw.id: (kw.intent_id, kw.text, kw.weight) for kw in keywords}
        assert after == before
        assert all(kw.normalized_text for kw in keywords)
    finally:
        session.close()
