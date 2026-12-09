from datetime import datetime, timezone
from flask import Blueprint, render_template, abort, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app.extensions import db
from app.models import Course, Lesson, Progress, Enrollment
from app.services.streak_service import update_streak
from app.services.achievement_service import check_and_award
from app.services.stats_service import enrolled_course_ids

bp = Blueprint("courses", __name__)


def _completed_ids():
    if not current_user.is_authenticated:
        return set()
    return {p.lesson_id for p in Progress.query.filter_by(user_id=current_user.id, status="completed")}


def _stats(course, done):
    lessons = [l for t in course.topics for l in t.lessons]
    n = sum(1 for l in lessons if l.id in done)
    return len(lessons), n, (round(100 * n / len(lessons)) if lessons else 0)


def _published_course(slug):
    return Course.query.filter_by(slug=slug, is_published=True).first_or_404()


def _ensure_enrolled(course_id):
    if not Enrollment.query.filter_by(user_id=current_user.id, course_id=course_id).first():
        db.session.add(Enrollment(user_id=current_user.id, course_id=course_id))


@bp.route("/courses")
def course_list():
    done, enrolled = _completed_ids(), enrolled_course_ids(current_user) if current_user.is_authenticated else set()
    lang = request.args.get("lang", "")
    courses = Course.query.filter_by(is_published=True).order_by(Course.id).all()
    langs = sorted({c.language for c in courses})
    shown = [c for c in courses if not lang or c.language == lang]
    return render_template("courses/list.html", rows=[(c, _stats(c, done), c.id in enrolled) for c in shown], langs=langs, lang=lang)


@bp.route("/courses/<slug>")
def course_detail(slug):
    course = _published_course(slug)
    done = _completed_ids()
    enrolled = current_user.is_authenticated and course.id in enrolled_course_ids(current_user)
    return render_template("courses/detail.html", course=course, done=done, stats=_stats(course, done), enrolled=enrolled)


@bp.route("/courses/<slug>/enroll", methods=["POST"])
@login_required
def enroll(slug):
    course = _published_course(slug)
    _ensure_enrolled(course.id)
    db.session.commit()
    flash(f"You are enrolled in {course.title}.", "success")
    return redirect(url_for("courses.course_detail", slug=slug))


@bp.route("/courses/<slug>/unenroll", methods=["POST"])
@login_required
def unenroll(slug):
    course = _published_course(slug)
    Enrollment.query.filter_by(user_id=current_user.id, course_id=course.id).delete()
    db.session.commit()
    flash("You left the course. Your progress is kept.", "info")
    return redirect(url_for("courses.course_detail", slug=slug))


def _published_lesson(lesson_id):
    lesson = db.get_or_404(Lesson, lesson_id)
    if not lesson.topic.course.is_published:
        abort(404)
    return lesson


def _neighbors(lesson):
    ordered = [l for t in lesson.topic.course.topics for l in t.lessons]
    i = ordered.index(lesson)
    return (ordered[i - 1] if i else None), (ordered[i + 1] if i + 1 < len(ordered) else None)


def _complete(lesson):
    """Marks a lesson done once, enrols the student, updates streak and achievements."""
    if Progress.query.filter_by(user_id=current_user.id, lesson_id=lesson.id).first():
        return False
    db.session.add(Progress(user_id=current_user.id, lesson_id=lesson.id, status="completed",
                            completed_at=datetime.now(timezone.utc)))
    _ensure_enrolled(lesson.topic.course_id)
    update_streak(current_user)
    for name in check_and_award(current_user):
        flash(f"Achievement unlocked: {name}", "success")
    db.session.commit()
    return True


def _render_lesson(lesson, results=None, score=0):
    prev, nxt = _neighbors(lesson)
    return render_template("courses/lesson.html", lesson=lesson, done=lesson.id in _completed_ids(),
                           prev=prev, nxt=nxt, results=results, score=score)


@bp.route("/lessons/<int:lesson_id>")
def lesson_view(lesson_id):
    return _render_lesson(_published_lesson(lesson_id))


@bp.route("/lessons/<int:lesson_id>/complete", methods=["POST"])
@login_required
def lesson_complete(lesson_id):
    lesson = _published_lesson(lesson_id)
    _complete(lesson)
    flash("Lesson marked as completed.", "success")
    return redirect(url_for("courses.lesson_view", lesson_id=lesson.id))


@bp.route("/lessons/<int:lesson_id>/quiz", methods=["POST"])
@login_required
def lesson_quiz(lesson_id):
    """Checks the answers on the server. The correct letters are never sent to the page beforehand."""
    lesson = _published_lesson(lesson_id)
    results = {q.id: (request.form.get(f"q{q.id}"), request.form.get(f"q{q.id}") == q.correct) for q in lesson.quiz}
    score = sum(ok for _, ok in results.values())
    if lesson.quiz and score == len(lesson.quiz) and _complete(lesson):
        flash("Quiz passed. Lesson completed!", "success")
    return _render_lesson(lesson, results, score)
