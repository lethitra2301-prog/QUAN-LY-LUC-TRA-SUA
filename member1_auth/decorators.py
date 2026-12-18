from functools import wraps

from flask import abort, g, session

from .user_repository import get_user_by_username


def login_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        username = session.get("member1_username")

        if not username:
            abort(401)

        user = get_user_by_username(username)

        if user is None or not user.is_active:
            session.pop("member1_username", None)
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