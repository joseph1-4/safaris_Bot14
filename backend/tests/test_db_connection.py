from sqlalchemy import text

from app.database.connection import engine


def test_can_connect_and_query():
    with engine.connect() as conn:
        result = conn.execute(text("SELECT 1"))
        assert result.scalar() == 1
