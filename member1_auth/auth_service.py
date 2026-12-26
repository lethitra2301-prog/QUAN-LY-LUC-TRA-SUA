from werkzeug.security import check_password_hash

from .user_repository import get_user_by_username


class AuthenticationError(Exception):
    """Lỗi xác thực tài khoản."""


class InvalidCredentialsError(AuthenticationError):
    """Sai tên đăng nhập hoặc mật khẩu."""


class AccountLockedError(AuthenticationError):
    """Tài khoản bị khóa (active = 0)."""


def authenticate_user(username: str, password: str):
    if not username or not password:
        raise InvalidCredentialsError()

    user = get_user_by_username(username)

    if user is None:
        raise InvalidCredentialsError()

    if not user.is_active:
        raise AccountLockedError()

    if not check_password_hash(user.password_hash, password):
        raise InvalidCredentialsError()

    return user
