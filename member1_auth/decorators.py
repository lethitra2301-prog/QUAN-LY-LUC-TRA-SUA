from functools import wraps

from flask import abort, g, session

from .user_repository import get_user_by_username


def login_required(function):
    """Yêu cầu đăng nhập. Dùng session key 'user_id' (đặt bởi routes.py)."""
    @wraps(function)
    def wrapper(*args, **kwargs):
        # Hỗ trợ cả hai key để tương thích ngược
        username = session.get("member1_username") or session.get("username")

        if not username or not session.get("user_id"):
            abort(401)

        user = get_user_by_username(username)

        if user is None or not user.is_active:
            session.pop("member1_username", None)
            session.pop("user_id", None)
            abort(401)

        g.current_user = user

        return function(*args, **kwargs)

    return wrapper


def role_required(*allowed_roles):
    def decorator(function):
        @wraps(function)
        @login_required
        def wrapper(*args, **kwargs):
            user = g.current_user

            if user.role not in allowed_roles:
                abort(403)

            return function(*args, **kwargs)

        return wrapper

    return decorator


def admin_required(function):
    return role_required("admin")(function)


def staff_required(function):
    return role_required("admin", "staff")(function)
