from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app.extensions import db
from app.models import User, Submission, Challenge, Achievement, UserAchievement
from app.services import stats_service as stats
from app.forms.auth import ChangePasswordForm

bp = Blueprint("student", __name__, url_prefix="/student")


@bp.before_request
@login_required
def _require_login():
    """Every /student/* route requires a logged-in user."""


@bp.route("/dashboard")
def dashboard():
    return render_template("student/dashboard.html", s=stats.dashboard_stats(current_user))


@bp.route("/courses")
def my_courses():
    return render_template("student/courses.html", rows=stats.course_progress(current_user))


@bp.route("/practice")
def practice():
    challenges = Challenge.query.filter_by(is_published=True).order_by(Challenge.points).all()
    return render_template("student/practice.html", challenges=challenges)


@bp.route("/submissions")
def submissions():
    # Ownership: queries are always filtered by the logged-in user's id.
    page = request.args.get("page", 1, type=int)
    pg = (Submission.query.filter_by(user_id=current_user.id, is_run_only=False)
          .order_by(Submission.created_at.desc()).paginate(page=page, per_page=15, error_out=False))
    return render_template("student/submissions.html", pg=pg)


@bp.route("/progress")
def progress():
    return render_template("student/progress.html", s=stats.dashboard_stats(current_user))


@bp.route("/achievements")
def achievements():
    earned = {ua.achievement_id: ua for ua in UserAchievement.query.filter_by(user_id=current_user.id)}
    return render_template("student/achievements.html", items=Achievement.query.all(), earned=earned)


@bp.route("/profile", methods=["GET", "POST"])
def profile():
    form = ChangePasswordForm()
    if form.validate_on_submit():
        if current_user.check_password(form.current.data):
            current_user.set_password(form.password.data)
            db.session.commit()
            flash("Password changed.", "success")
            return redirect(url_for("student.profile"))
        form.current.errors = [*form.current.errors, "Current password is wrong."]
    return render_template("student/profile.html", form=form)


@bp.route("/settings", methods=["GET", "POST"])
def settings():
    if request.method == "POST":
        current_user.paste_restriction = "paste_restriction" in request.form
        current_user.show_on_leaderboard = "show_on_leaderboard" in request.form
        db.session.commit()
        flash("Settings saved.", "success")
        return redirect(url_for("student.settings"))
    return render_template("student/settings.html")


@bp.route("/leaderboard")
def leaderboard():
    """Only students who opted in appear, and only username + points are shown."""
    rows = (User.query.filter_by(role="student", show_on_leaderboard=True, is_active_account=True)
            .order_by(User.total_points.desc(), User.username).limit(20).all())
    return render_template("student/leaderboard.html", rows=rows)
