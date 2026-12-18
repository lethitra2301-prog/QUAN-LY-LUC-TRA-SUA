from functools import wraps


def has_role(user, allowed_roles):
    if user is None:
        return False

    if not user.is_active:
        return False

    return user.role in allowed_roles


def admin_required(function):
    @wraps(function)
    def wrapper(user, *args, **kwargs):
        if not has_role(user, ["admin"]):
            raise PermissionError("Bạn không có quyền Admin.")

        return function(user, *args, **kwargs)

    return wrapper


def staff_required(function):
    @wraps(function)
    def wrapper(user, *args, **kwargs):
        if not has_role(user, ["admin", "staff"]):
            raise PermissionError("Bạn không có quyền truy cập.")

        return function(user, *args, **kwargs)

    return wrapper