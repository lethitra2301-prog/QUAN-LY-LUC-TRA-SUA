import os

from sqlalchemy import create_engine, text
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

_engine = None


def get_engine():
    """Tạo engine theo yêu cầu (lazy) để import module không bao giờ crash
    khi chưa cấu hình DATABASE_URL."""
    global _engine

    if _engine is None:
        if not DATABASE_URL:
            raise RuntimeError(
                "Chưa cấu hình DATABASE_URL trong file .env"
            )

        _engine = create_engine(
            DATABASE_URL,
            pool_pre_ping=True,
        )

    return _engine


def test_connection():
    with get_engine().connect() as connection:
        result = connection.execute(text("SELECT DB_NAME()"))
        return result.scalar()
