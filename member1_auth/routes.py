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

    session.pop("member1_username", None)
    session["member1_username"] = user.username

    flash("Đăng nhập thành công!", "success")
    return redirect("/")


@auth_bp.route("/logout", methods=["POST"])
def logout():
    session.pop("member1_username", None)

    flash("Bạn đã đăng xuất.", "success")
    return redirect(url_for("member1_auth.login"))