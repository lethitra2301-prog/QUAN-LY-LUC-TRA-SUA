from flask import Blueprint, render_template, request, redirect, session, flash
from sqlalchemy.exc import IntegrityError

from extensions import db
from models import User

auth_bp = Blueprint("auth", __name__)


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

        session.clear()
        session["user_id"] = user.id
        session["username"] = user.username
        session["full_name"] = user.full_name
        session["role"] = user.role

        flash("Đăng nhập thành công!", "success")
        return redirect("/")

    return render_template("login.html")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if session.get("user_id"):
        return redirect("/")

    if request.method == "POST":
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

        existing_user = User.query.filter_by(username=username).first()

        if existing_user:
            flash("Tên đăng nhập đã tồn tại!", "error")
            return render_template("register.html")

        new_user = User(
            username=username,
            full_name=full_name,
            role="staff",
            active=True
        )
        new_user.set_password(password)

        try:
            db.session.add(new_user)
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash("Tên đăng nhập đã tồn tại!", "error")
            return render_template("register.html")
        except Exception:
            db.session.rollback()
            raise

        flash("Đăng ký thành công! Vui lòng đăng nhập.", "success")
        return redirect("/login")

    return render_template("register.html")


@auth_bp.route("/logout", methods=["GET", "POST"])
def logout():
    session.clear()
    flash("Bạn đã đăng xuất!", "success")
    return redirect("/login")
