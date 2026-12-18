from flask import (
    Blueprint,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from .auth_service import authenticate_user


auth_bp = Blueprint(
    "member1_auth",
    __name__,
    url_prefix="/member1-auth",
    template_folder="templates",
)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("member1_auth/login.html")

    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")

    user = authenticate_user(username, password)

    if user is None:
        flash("Tên đăng nhập hoặc mật khẩu không đúng.", "error")
        return redirect(url_for("member1_auth.login"))

    session["member1_username"] = user.username
    session["user_id"] = user.id
    session["username"] = user.username
    session["full_name"] = user.full_name
    session["role"] = user.role

    flash("Đăng nhập thành công!", "success")
    return redirect("/")


@auth_bp.route("/logout", methods=["POST"])
def logout():
    for key in (
        "member1_username",
        "user_id",
        "username",
        "full_name",
        "role",
    ):
        session.pop(key, None)

    flash("Bạn đã đăng xuất.", "success")
    return redirect(url_for("member1_auth.login"))