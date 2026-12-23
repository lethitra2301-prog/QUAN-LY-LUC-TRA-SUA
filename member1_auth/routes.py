from flask import (
    Blueprint,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from werkzeug.security import generate_password_hash

from .auth_service import authenticate_user
from .database import engine
from .user_repository import get_user_by_username


auth_bp = Blueprint(
    "member1_auth",
    __name__,
    template_folder="templates",
)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html")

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


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "GET":
        return render_template("register.html")

    full_name = request.form.get("full_name", "").strip()
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")
    confirm_password = request.form.get("confirm_password", "")

    if not full_name or not username or not password or not confirm_password:
        flash("Vui lòng nhập đầy đủ thông tin.", "error")
        return redirect(url_for("member1_auth.register"))

    if len(username) > 50:
        flash("Tên đăng nhập không được vượt quá 50 ký tự.", "error")
        return redirect(url_for("member1_auth.register"))

    if len(full_name) > 100:
        flash("Họ tên không được vượt quá 100 ký tự.", "error")
        return redirect(url_for("member1_auth.register"))

    if len(password) < 6:
        flash("Mật khẩu phải có ít nhất 6 ký tự.", "error")
        return redirect(url_for("member1_auth.register"))

    if password != confirm_password:
        flash("Mật khẩu xác nhận không khớp.", "error")
        return redirect(url_for("member1_auth.register"))

    if get_user_by_username(username) is not None:
        flash("Tên đăng nhập đã tồn tại. Vui lòng chọn tên khác.", "error")
        return redirect(url_for("member1_auth.register"))

    password_hash = generate_password_hash(password)

    try:
        with engine.begin() as connection:
            connection.execute(
                text("""
                    INSERT INTO [user]
                        (username, password_hash, full_name, role, active)
                    VALUES
                        (:username, :password_hash, :full_name, :role, :active)
                """),
                {
                    "username": username,
                    "password_hash": password_hash,
                    "full_name": full_name,
                    "role": "staff",
                    "active": 1,
                },
            )
    except IntegrityError:
        flash("Tên đăng nhập đã tồn tại. Vui lòng chọn tên khác.", "error")
        return redirect(url_for("member1_auth.register"))
    except Exception:
        flash("Đăng ký thất bại. Vui lòng kiểm tra kết nối cơ sở dữ liệu.", "error")
        return redirect(url_for("member1_auth.register"))

    flash("Đăng ký tài khoản thành công. Vui lòng đăng nhập.", "success")
    return redirect(url_for("member1_auth.login"))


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
