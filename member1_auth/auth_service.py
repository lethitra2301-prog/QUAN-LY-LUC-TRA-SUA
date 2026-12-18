from werkzeug.security import check_password_hash

from .user_repository import get_user_by_username


def authenticate_user(username: str, password: str):
    if not username or not password:
        return None

    user = get_user_by_username(username)

    if user is None:
        return None

    if not user.is_active:
        return None

    if not check_password_hash(user.password_hash, password):
        return None

    return user