import os

from sqlalchemy import create_engine, text
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

_engine = None


def get_engine():
    """Create the engine lazily so importing the module does not require configuration."""
    global _engine

    if _engine is None:
        if not DATABASE_URL:
            raise RuntimeError(
                "Chưa cấu hình DATABASE_URL trong file .env"
            )

        database_url = DATABASE_URL
        if database_url.startswith("postgres://"):
            database_url = database_url.replace("postgres://", "postgresql://", 1)

        _engine = create_engine(database_url, pool_pre_ping=True)

    return _engine


def test_connection():
    engine = get_engine()
    with engine.connect() as connection:
        connection.execute(text("SELECT 1")).scalar_one()
        return engine.url.database
