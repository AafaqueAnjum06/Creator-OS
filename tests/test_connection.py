import pytest


def test_database_connection(db):
    """Test that the test database connection works."""
    from sqlalchemy import text
    result = db.execute(text("SELECT 1"))
    assert result.scalar() == 1
from sqlalchemy import text

from app.core.database import engine


try:
    with engine.connect() as connection:
        result = connection.execute(text("SELECT 1"))

        print("Database Connected")
        print(result.scalar())

except Exception as e:
    print(e)