from extensions import db
from models import User as UserRecord

from .models import User


def get_user_by_username(username: str):
    if not username or not username.strip():
        return None

    record = db.session.query(UserRecord).filter_by(
        username=username.strip()
    ).first()

    if record is None:
        return None

    return User(
        id=record.id,
        username=record.username,
        password_hash=record.password_hash,
        full_name=record.full_name,
        role=record.role,
        is_active=record.active,
    )
