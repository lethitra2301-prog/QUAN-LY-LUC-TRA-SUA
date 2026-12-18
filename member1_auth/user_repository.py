from sqlalchemy import text

from .database import engine
from .models import User


def get_user_by_username(username: str):
    if not username or not username.strip():
        return None

    query = text("""
        SELECT
            id,
            username,
            password_hash,
            full_name,
            role,
            is_active,
            created_at
        FROM dbo.Users
        WHERE username = :username
    """)

    with engine.connect() as connection:
        row = connection.execute(
            query,
            {"username": username.strip()}
        ).first()

    return User.from_database_row(row)