from extensions import db
from models import User as UserModel
from .models import User


def get_user_by_username(username: str):
    if not username or not username.strip():
        return None

    user = db.session.execute(
        db.select(UserModel).filter_by(username=username.strip())
    ).scalar_one_or_none()

    if user is None:
        return None

    return User(
        id=user.id,
        username=user.username,
        password_hash=user.password_hash,
        full_name=user.full_name,
        role=user.role,
        is_active=bool(user.active),
        employee_id=user.employee_id,
    )
