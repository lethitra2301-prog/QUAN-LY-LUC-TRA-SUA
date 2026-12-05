
from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    session,
    flash,
    url_for
)

from models import User
from utils import login_required, admin_required


# Khởi tạo Blueprint xác thực
auth_bp = Blueprint("auth", __name__)


# Đăng nhập
@auth_bp.route("/login", methods=["GET", "POST"])
def login():

    if session.get("user_id"):
        return redirect("/")

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if not username or not password:
            flash("Vui lòng nhập đầy đủ thông tin!", "error")
            return render_template("login.html")

        user = User.query.filter_by(username=username).first()

        if user is None or not user.check_password(password):
            flash("Tên đăng nhập hoặc mật khẩu không đúng!", "error")
            return render_template("login.html")

        if not user.active:
            flash("Tài khoản đã bị khóa!", "error")
            return render_template("login.html")

        # Lưu thông tin người dùng vào session
        session.clear()
        session["user_id"] = user.id
        session["username"] = user.username
        session["full_name"] = user.full_name
        session["role"] = user.role

        flash("Đăng nhập thành công!", "success")
        return redirect("/")

    return render_template("login.html")


# Đăng xuất
@auth_bp.route("/logout", methods=["GET", "POST"])
@login_required
def logout():

    session.clear()

    flash("Bạn đã đăng xuất!", "success")
    return redirect(url_for("auth.login"))
