from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user
from ..extensions import db, limiter
from ..models import User

bp = Blueprint("auth", __name__)

@bp.route("/register", methods=["GET", "POST"])
@limiter.limit("10 per minute")
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.index"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "").strip()
        if not username or not email or not password:
            flash("모든 필드를 입력하세요.")
            return redirect(url_for("auth.register"))
        if User.query.filter((User.username == username) | (User.email == email)).first():
            flash("이미 존재하는 계정입니다.")
            return redirect(url_for("auth.register"))
        user = User(username=username, email=email)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        login_user(user)
        flash("회원가입이 완료되었습니다. 바로 서비스를 이용할 수 있습니다.")
        return redirect(url_for("main.index"))
    return render_template("register.html")

@bp.route("/login", methods=["GET", "POST"])
@limiter.limit("20 per minute")
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.index"))
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "").strip()
        user = User.query.filter_by(email=email).first()
        if not user or not user.check_password(password):
            flash("로그인 정보가 올바르지 않습니다.")
            return redirect(url_for("auth.login"))
        if not user.is_active_user:
            flash(user.suspension_reason or "정지된 계정입니다. 관리자에게 문의하세요.")
            return redirect(url_for("auth.login"))
        login_user(user)
        flash("로그인되었습니다.")
        return redirect(url_for("main.index"))
    return render_template("login.html")

@bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("로그아웃되었습니다.")
    return redirect(url_for("main.index"))
