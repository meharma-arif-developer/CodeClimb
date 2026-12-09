import csv, io
from flask import Response, Blueprint, render_template, request, redirect, url_for, flash, abort, current_app
from flask_login import current_user
from sqlalchemy import func, case
from sqlalchemy.exc import IntegrityError
from app.extensions import db
from app.models import AssessmentAttempt, User, Course, Challenge, Submission, Progress
from app.models.user import ROLE_STUDENT
from app.services import stats_service
from app.services.admin_config import ENTITIES, parse_form, build_fields, row_values, delete_blocker

bp = Blueprint("admin", __name__, url_prefix="/admin")
EN = "<any(%s):entity>" % ",".join(repr(k) for k in ENTITIES)


@bp.before_request
def _guard():
    """Backend role check for EVERY /admin route: anonymous -> login, student -> 403."""
    if not current_user.is_authenticated:
        return current_app.login_manager.unauthorized()
    if not current_user.is_admin:
        abort(403)


@bp.route("/dashboard")
def dashboard():
    graded = Submission.query.filter_by(is_run_only=False)
    total, acc = graded.count(), graded.filter_by(status="Accepted").count()
    by_status = db.session.query(Submission.status, func.count()).filter(
        Submission.is_run_only.is_(False)).group_by(Submission.status).all()
    cards = [("Students", User.query.filter_by(role=ROLE_STUDENT).count()), ("Courses", Course.query.count()),
             ("Challenges", Challenge.query.count()), ("Graded submissions", total),
             ("Acceptance rate", f"{round(100 * acc / total)}%" if total else "No data yet")]
    return render_template("admin/dashboard.html", cards=cards, by_status=by_status)


# ---------- generic content management ----------
@bp.route("/" + EN)
def entity_list(entity):
    cfg = ENTITIES[entity]
    m = cfg["model"]
    pg = m.query.order_by(m.id.desc()).paginate(page=request.args.get("page", 1, type=int), per_page=25, error_out=False)
    return render_template("admin/list.html", entity=entity, cfg=cfg, pg=pg,
                           rows=[(o.id, row_values(cfg, o)) for o in pg.items])


def _form(entity, obj=None):
    cfg, error = ENTITIES[entity], None
    if request.method == "POST":
        values, errors = parse_form(cfg, request.form)
        if not errors:
            target = obj or cfg["model"]()
            for k, v in values.items():
                setattr(target, k, v)
            db.session.add(target)
            try:
                db.session.commit()
                flash("Saved.", "success")
                return redirect(url_for("admin.entity_list", entity=entity))
            except IntegrityError:
                db.session.rollback()
                error = "That value already exists (slug, code, topic order or hint level must be unique)."
        return render_template("admin/form.html", entity=entity, cfg=cfg, obj=obj, error=error,
                               fields=build_fields(cfg, form=request.form, errors=errors)), 400
    return render_template("admin/form.html", entity=entity, cfg=cfg, obj=obj, error=None,
                           fields=build_fields(cfg, obj=obj))


@bp.route("/" + EN + "/new", methods=["GET", "POST"])
def entity_new(entity):
    return _form(entity)


@bp.route("/" + EN + "/<int:oid>/edit", methods=["GET", "POST"])
def entity_edit(entity, oid):
    return _form(entity, db.get_or_404(ENTITIES[entity]["model"], oid))


@bp.route("/" + EN + "/<int:oid>/delete", methods=["POST"])
def entity_delete(entity, oid):
    obj = db.get_or_404(ENTITIES[entity]["model"], oid)
    reason = delete_blocker(entity, obj)
    if reason:
        flash(reason, "danger")
    else:
        db.session.delete(obj)
        db.session.commit()
        flash("Deleted.", "success")
    return redirect(url_for("admin.entity_list", entity=entity))


# ---------- students ----------
@bp.route("/students")
def students():
    q = request.args.get("q", "").strip()
    query = User.query.filter_by(role=ROLE_STUDENT)
    if q:
        query = query.filter(User.username.ilike(f"%{q}%") | User.email.ilike(f"%{q}%"))
    return render_template("admin/students.html", users=query.order_by(User.created_at.desc()).limit(200).all(), q=q)


@bp.route("/students/<int:uid>")
def student_detail(uid):
    u = db.get_or_404(User, uid)
    if u.is_admin:
        abort(404)
    return render_template("admin/student.html", u=u, s=stats_service.dashboard_stats(u))


@bp.route("/students/<int:uid>/toggle", methods=["POST"])
def student_toggle(uid):
    u = db.get_or_404(User, uid)
    if u.is_admin:
        abort(403)  # admin accounts cannot be disabled from the UI
    u.is_active_account = not u.is_active_account
    db.session.commit()
    flash(f"Account {'enabled' if u.is_active_account else 'disabled'}.", "success")
    return redirect(url_for("admin.student_detail", uid=uid))


# ---------- submissions and reports ----------
@bp.route("/submissions")
def submissions():
    status = request.args.get("status", "")
    q = Submission.query.filter_by(is_run_only=False)
    if status:
        q = q.filter_by(status=status)
    pg = q.order_by(Submission.created_at.desc()).paginate(page=request.args.get("page", 1, type=int), per_page=25, error_out=False)
    return render_template("admin/submissions.html", pg=pg, status=status)


@bp.route("/submissions/<int:sid>")
def submission_detail(sid):
    return render_template("admin/submission.html", s=db.get_or_404(Submission, sid))


def _report_rows():
    ok = func.sum(case((Submission.status == "Accepted", 1), else_=0))
    attempts = {u: (n, int(a or 0)) for u, n, a in db.session.query(
        Submission.user_id, func.count(), ok).filter(Submission.is_run_only.is_(False)).group_by(Submission.user_id)}
    solved = {u: n for u, n in db.session.query(Submission.user_id, func.count(Submission.challenge_id.distinct())).filter(
        Submission.is_run_only.is_(False), Submission.status == "Accepted").group_by(Submission.user_id)}
    lessons = dict(db.session.query(Progress.user_id, func.count()).group_by(Progress.user_id).all())
    rows = []
    for u in User.query.filter_by(role=ROLE_STUDENT).order_by(User.total_points.desc()).limit(500):
        n, a = attempts.get(u.id, (0, 0))
        rows.append(dict(u=u, attempts=n, rate=round(100 * a / n) if n else None,
                         solved=solved.get(u.id, 0), lessons=lessons.get(u.id, 0)))
    return rows


# ---------- similarity review (flags are hints for a human, never an accusation) ----------
@bp.route("/similarity")
def similarity():
    rows = Submission.query.filter_by(flagged_for_review=True).order_by(Submission.created_at.desc()).limit(100).all()
    return render_template("admin/similarity.html", rows=rows)


@bp.route("/similarity/<int:sid>")
def similarity_detail(sid):
    from app.services.similarity_service import best_match
    s = db.get_or_404(Submission, sid)
    if not s.flagged_for_review:
        abort(404)
    other, score = best_match(s)
    return render_template("admin/similarity_detail.html", s=s, other=other, score=score)


@bp.route("/similarity/<int:sid>/review", methods=["POST"])
def similarity_review(sid):
    s = db.get_or_404(Submission, sid)
    decision = request.form.get("decision")
    if not s.flagged_for_review or decision not in ("cleared", "follow_up"):
        abort(400)
    s.review_status, s.reviewed_by = decision, current_user.id
    db.session.commit()
    flash("Review saved.", "success")
    return redirect(url_for("admin.similarity"))


def _csv_safe(value):
    """Stop spreadsheet formula injection: cells that start with = + - @ are prefixed."""
    text = "" if value is None else str(value)
    return "'" + text if text[:1] in ("=", "+", "-", "@") else text


@bp.route("/reports")
def reports():
    return render_template("admin/reports.html", rows=_report_rows())


@bp.route("/reports.csv")
def reports_csv():
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["username", "email", "points", "solved", "attempts", "success_rate_percent", "lessons_completed", "current_streak"])
    for r in _report_rows():
        w.writerow([_csv_safe(x) for x in (r["u"].username, r["u"].email, r["u"].total_points, r["solved"],
                                           r["attempts"], r["rate"], r["lessons"], r["u"].current_streak)])
    return Response(out.getvalue(), mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=student_report.csv"})


@bp.route("/assessment-attempts")
def assessment_attempts():
    rows = (AssessmentAttempt.query.order_by(AssessmentAttempt.started_at.desc()).limit(200).all())
    users = {u.id: u for u in User.query.filter(User.id.in_({r.user_id for r in rows}))} if rows else {}
    return render_template("admin/attempts.html", rows=rows, users=users)


@bp.route("/settings")
def settings():
    """Read-only system status. Never shows secret values."""
    cfg = current_app.config
    rows = [("Code execution (Judge0)", "Configured" if cfg.get("JUDGE0_BASE_URL") and cfg.get("JUDGE0_API_KEY") else "NOT configured: Run/Submit will fail"),
            ("Password-reset email", "SMTP configured" if cfg.get("MAIL_SERVER") else "Not configured (link is printed in the terminal)"),
            ("Secret key", "Default value: change it in .env" if cfg["SECRET_KEY"] in ("dev-only-insecure-key", "change-me-to-a-long-random-string") else "Custom value set"),
            ("Secure cookies (HTTPS)", "On" if cfg.get("SESSION_COOKIE_SECURE") else "Off")]
    return render_template("admin/settings.html", rows=rows)
