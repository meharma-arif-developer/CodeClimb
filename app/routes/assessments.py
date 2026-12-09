import random
from datetime import datetime, timedelta, timezone
from flask import Blueprint, render_template, redirect, url_for, flash
from flask_login import login_required, current_user
from app.extensions import db
from app.models import Assessment, AssessmentAttempt, Submission

bp = Blueprint("assessments", __name__, url_prefix="/student/assessments")


@bp.before_request
@login_required
def _login():
    pass


def _now():
    return datetime.now(timezone.utc).replace(tzinfo=None)  # naive UTC, matches stored values


def _window_end(a):
    end = a.started_at + timedelta(minutes=a.assessment.duration_min)
    d = a.assessment.deadline
    return min(end, d) if d else end


def _solved(a):
    """Challenges solved (Accepted) inside the attempt's time window."""
    ids = [q.challenge_id for q in a.assessment.questions]
    rows = db.session.query(Submission.challenge_id).filter(
        Submission.user_id == a.user_id, Submission.challenge_id.in_(ids), Submission.is_run_only.is_(False),
        Submission.status == "Accepted", Submission.created_at >= a.started_at,
        Submission.created_at <= _window_end(a)).distinct()
    return {r[0] for r in rows}


def _finish(a):
    if a.submitted_at is None:
        a.score, a.total = len(_solved(a)), len(a.assessment.questions)
        a.submitted_at = min(_now(), _window_end(a))
        db.session.commit()


def _get(aid):
    return Assessment.query.filter_by(id=aid, is_published=True).first_or_404()


def _attempt(aid):
    return AssessmentAttempt.query.filter_by(user_id=current_user.id, assessment_id=aid).first()


@bp.route("")
def index():
    items = Assessment.query.filter_by(is_published=True).order_by(Assessment.id.desc()).all()
    attempts = {a.assessment_id: a for a in AssessmentAttempt.query.filter_by(user_id=current_user.id)}
    return render_template("student/assessments.html", items=items, attempts=attempts, now=_now())


@bp.route("/<int:aid>/start", methods=["POST"])
def start(aid):
    a = _get(aid)
    if not _attempt(aid):
        if not a.questions:
            flash("This assessment has no questions yet.", "warning")
            return redirect(url_for("assessments.index"))
        if a.deadline and _now() >= a.deadline:
            flash("This assessment is closed.", "warning")
            return redirect(url_for("assessments.index"))
        db.session.add(AssessmentAttempt(user_id=current_user.id, assessment_id=aid))
        db.session.commit()
    return redirect(url_for("assessments.take", aid=aid))


@bp.route("/<int:aid>")
def take(aid):
    a, att = _get(aid), _attempt(aid)
    if not att:
        flash("Start the assessment first.", "info")
        return redirect(url_for("assessments.index"))
    if att.submitted_at is None and _now() >= _window_end(att):
        _finish(att)  # time is up: score what was solved in time
    qs = sorted(a.questions, key=lambda q: q.id)
    if a.randomize:
        random.Random(att.id).shuffle(qs)  # stable per attempt, different between students
    remaining = 0 if att.submitted_at else max(0, int((_window_end(att) - _now()).total_seconds()))
    return render_template("student/assessment.html", a=a, att=att, qs=qs, solved=_solved(att), remaining=remaining)


@bp.route("/<int:aid>/finish", methods=["POST"])
def finish(aid):
    _get(aid)
    att = _attempt(aid)
    if att:
        _finish(att)
    return redirect(url_for("assessments.take", aid=aid))
