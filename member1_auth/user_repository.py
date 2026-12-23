from sqlalchemy import text

from extensions import db

from .models import User

SELECT_USER_COLUMNS = """
    id,
    username,
    password_hash,
    full_name,
    role,
    active AS is_active
"""


def get_user_by_username(username: str):
    if not username or not username.strip():
        return None

    query = text(f"""
        SELECT
            {SELECT_USER_COLUMNS}
        FROM [user]
        WHERE username = :username
    """)

    row = (
        db.session.execute(
            query,
            {"username": username.strip()}
        )
        .mappings()
        .first()
    )

    return User.from_database_row(row)
