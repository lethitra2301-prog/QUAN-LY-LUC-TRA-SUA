from flask import (
    Blueprint,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from .auth_service import (
    AccountLockedError,
    InvalidCredentialsError,
    authenticate_user,
)

SESSION_KEYS = (
    "member1_username",
    "user_id",
    "username",
    "full_name",
    "role",
)

auth_bp = Blueprint("member1_auth", __name__)


def _establish_session(user):
    session["member1_username"] = user.username
    session["user_id"] = user.id
    session["username"] = user.username
    session["full_name"] = user.full_name
    session["role"] = user.role


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        return redirect("/")

    if request.method == "GET":
        return render_template("login.html")

    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")

    if not username or not password:
        flash("Vui lòng nhập đầy đủ thông tin!", "error")
        return render_template("login.html")

    try:
        user = authenticate_user(username, password)
    except AccountLockedError:
        flash("Tài khoản đã bị khóa!", "error")
        return render_template("login.html")
    except InvalidCredentialsError:
        flash("Tên đăng nhập hoặc mật khẩu không đúng!", "error")
        return render_template("login.html")

    _establish_session(user)

    flash("Đăng nhập thành công!", "success")
    return redirect("/")


@auth_bp.route("/logout", methods=["GET", "POST"])
def logout():
    for key in SESSION_KEYS:
        session.pop(key, None)

    flash("Bạn đã đăng xuất!", "success")
    return redirect(url_for("member1_auth.login"))
