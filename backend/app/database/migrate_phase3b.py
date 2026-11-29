"""Phase 3B migration: keyword matching metadata.

Adds normalized_text / match_type / language / is_active to the existing
`keywords` table. Additive only:
  - No table is dropped and no existing row is deleted.
  - normalized_text is added nullable first, backfilled from the current
    `text` column via the same normalize() used at runtime, then locked
    to NOT NULL once every row has a value.
  - match_type/language/is_active are added with a DB-level DEFAULT, so
    existing rows are filled in the same statement that adds the column.
  - The composite uq_intent_keyword(intent_id, text) constraint is left
    untouched; no global uniqueness constraint is introduced on keyword
    text, since the same word can legitimately belong to more than one
    intent.

Safe to run more than once: every ALTER uses IF NOT EXISTS, and the
backfill is idempotent because it is a pure function of `text`.
"""

from sqlalchemy import text as sql

from app.database.connection import SessionLocal, engine
from app.database.models import Keyword
from chatbot.preprocessing import normalize

# Keywords already in the knowledge base before Phase 3B that are Kiswahili,
# so the backfill can tag `language` correctly instead of defaulting
# everything to "en" (seed.py re-tags all of these explicitly afterwards;
# this is just so the migration step itself never leaves a wrong value).
_KNOWN_SWAHILI_TEXT = {"habari", "mambo", "bei", "gharama", "malipo", "kwaheri"}


def add_columns() -> None:
    with engine.begin() as conn:
        conn.execute(
            sql("ALTER TABLE keywords ADD COLUMN IF NOT EXISTS normalized_text VARCHAR(50)")
        )
        conn.execute(
            sql(
                "ALTER TABLE keywords ADD COLUMN IF NOT EXISTS match_type VARCHAR(10) "
                "NOT NULL DEFAULT 'token'"
            )
        )
        conn.execute(
            sql(
                "ALTER TABLE keywords ADD COLUMN IF NOT EXISTS language VARCHAR(10) "
                "NOT NULL DEFAULT 'en'"
            )
        )
        conn.execute(
            sql(
                "ALTER TABLE keywords ADD COLUMN IF NOT EXISTS is_active BOOLEAN "
                "NOT NULL DEFAULT TRUE"
            )
        )


def backfill_normalized_text() -> None:
    session = SessionLocal()
    try:
        for keyword in session.query(Keyword).all():
            normalized = normalize(keyword.text)
            keyword.normalized_text = normalized
            keyword.match_type = "phrase" if " " in normalized else "token"
            if keyword.text in _KNOWN_SWAHILI_TEXT:
                keyword.language = "sw"
        session.commit()
    finally:
        session.close()


def enforce_not_null() -> None:
    with engine.begin() as conn:
        conn.execute(sql("ALTER TABLE keywords ALTER COLUMN normalized_text SET NOT NULL"))


def migrate() -> None:
    add_columns()
    backfill_normalized_text()
    enforce_not_null()


if __name__ == "__main__":
    migrate()
    print("Phase 3B migration complete: normalized_text, match_type, language, is_active added.")
