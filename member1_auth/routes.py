from flask import (
    Blueprint,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from sqlalchemy.exc import IntegrityError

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
    "employee_id",
)

auth_bp = Blueprint("member1_auth", __name__)


def _establish_session(user):
    session["member1_username"] = user.username
    session["user_id"] = user.id
    session["username"] = user.username
    session["full_name"] = user.full_name
    session["role"] = user.role
    session["employee_id"] = user.employee_id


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


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if session.get("user_id"):
        return redirect("/")

    if request.method == "GET":
        return render_template("register.html")

    full_name = request.form.get("full_name", "").strip()
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")
    confirm_password = request.form.get("confirm_password", "")

    if not full_name or not username or not password or not confirm_password:
        flash("Vui lòng nhập đầy đủ thông tin!", "error")
        return render_template("register.html")

    if password != confirm_password:
        flash("Mật khẩu xác nhận không khớp!", "error")
        return render_template("register.html")

    if len(password) < 6:
        flash("Mật khẩu phải có ít nhất 6 ký tự!", "error")
        return render_template("register.html")

    from .user_repository import get_user_by_username
    from extensions import db
    from models import User

    if get_user_by_username(username) is not None:
        flash("Tên đăng nhập đã tồn tại!", "error")
        return render_template("register.html")

    new_user = User(username=username, full_name=full_name, role="staff", active=True)
    new_user.set_password(password)

    try:
        db.session.add(new_user)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        flash("Tên đăng nhập đã tồn tại!", "error")
        return render_template("register.html")

    flash("Đăng ký thành công! Vui lòng đăng nhập.", "success")
    return redirect(url_for("member1_auth.login"))


@auth_bp.get("/register/username-availability")
def username_availability():
    username = request.args.get("username", "").strip()
    if not username:
        return jsonify({"error": "Vui lòng nhập tên đăng nhập."}), 400

    from .user_repository import get_user_by_username

    return jsonify({
        "available": get_user_by_username(username) is None
    })


@auth_bp.route("/logout", methods=["GET", "POST"])
def logout():
    for key in SESSION_KEYS:
        session.pop(key, None)

    flash("Bạn đã đăng xuất!", "success")
    return redirect(url_for("member1_auth.login"))
