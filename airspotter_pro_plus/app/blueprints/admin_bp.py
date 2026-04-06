from datetime import datetime
from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from ..extensions import db
from ..models import Notification, Report, User, Video, MicroPost
from ..utils import create_notification

bp = Blueprint("admin_bp", __name__, url_prefix="/ops")

def admin_required():
    return current_user.is_authenticated and current_user.is_admin

@bp.before_request
def _guard():
    if not admin_required():
        return redirect(url_for("auth.login"))

@bp.route("/")
@login_required
def dashboard():
    return render_template(
        "admin/dashboard.html",
        user_count=User.query.count(),
        video_count=Video.query.count(),
        report_count=Report.query.filter_by(status="open").count(),
        open_reports=Report.query.order_by(Report.created_at.desc()).limit(50).all(),
        suspended_users=User.query.filter_by(is_active_user=False).order_by(User.created_at.desc()).limit(30).all(),
        active_users=User.query.order_by(User.created_at.desc()).limit(50).all(),
        recent_posts=MicroPost.query.order_by(MicroPost.created_at.desc()).limit(10).all(),
        unread_notifications=Notification.query.filter_by(is_read=False).count(),
    )

@bp.route("/reports/<int:report_id>/close", methods=["POST"])
@login_required
def close_report(report_id):
    report = Report.query.get_or_404(report_id)
    report.status = "closed"
    db.session.commit()
    flash("신고를 처리 완료로 변경했습니다.")
    return redirect(url_for("admin_bp.dashboard"))

@bp.route("/reports/<int:report_id>/delete-video", methods=["POST"])
@login_required
def delete_reported_video(report_id):
    report = Report.query.get_or_404(report_id)
    if report.video:
        create_notification(report.video.user_id, "moderation", "관리자에 의해 영상이 삭제되었습니다", report.reason[:120], url_for("main.index"))
        db.session.delete(report.video)
    report.status = "closed"
    db.session.commit()
    flash("신고된 영상을 삭제했습니다.")
    return redirect(url_for("admin_bp.dashboard"))

@bp.route("/users/<int:user_id>/suspend", methods=["POST"])
@login_required
def suspend_user(user_id):
    user = User.query.get_or_404(user_id)
    if user.is_admin:
        flash("관리자 계정은 정지할 수 없습니다.")
        return redirect(url_for("admin_bp.dashboard"))
    user.is_active_user = False
    user.suspended_at = datetime.utcnow()
    user.suspension_reason = request.form.get("reason", "계정이 운영 정책에 따라 정지되었습니다.").strip()
    create_notification(user.id, "account_suspended", "계정이 정지되었습니다", user.suspension_reason, url_for("main.index"))
    db.session.commit()
    flash("사용자를 정지했습니다.")
    return redirect(url_for("admin_bp.dashboard"))

@bp.route("/users/<int:user_id>/unsuspend", methods=["POST"])
@login_required
def unsuspend_user(user_id):
    user = User.query.get_or_404(user_id)
    user.is_active_user = True
    user.suspension_reason = ""
    create_notification(user.id, "account_restored", "계정 정지가 해제되었습니다", "다시 서비스를 이용할 수 있습니다.", url_for("main.index"))
    db.session.commit()
    flash("사용자 정지를 해제했습니다.")
    return redirect(url_for("admin_bp.dashboard"))
