from functools import wraps
from flask import session, redirect, flash


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            flash("Vui lòng đăng nhập để tiếp tục!", "error")
            return redirect("/login")

        return view(*args, **kwargs)

    return wrapped


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            flash("Vui lòng đăng nhập để tiếp tục!", "error")
            return redirect("/login")

        if session.get("role") != "admin":
            flash("Bạn không có quyền truy cập chức năng này!", "error")
            return redirect("/")

        return view(*args, **kwargs)

    return wrapped
