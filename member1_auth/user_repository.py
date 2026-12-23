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
            active AS is_active,
            CAST(NULL AS DATETIME2) AS created_at
        FROM [user]
        WHERE username = :username
    """)

    with engine.connect() as connection:
        row = connection.execute(
            query,
            {"username": username.strip()}
        ).first()

    return User.from_database_row(row)