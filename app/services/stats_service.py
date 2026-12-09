"""All student statistics are computed from real database rows (no hardcoded numbers)."""
from datetime import date, timedelta
from sqlalchemy import func, case
from app.extensions import db
from app.models import Submission, Challenge, Topic, Course, Progress, UserAchievement, Enrollment


def _graded(user):
    return Submission.query.filter_by(user_id=user.id, is_run_only=False)


def enrolled_course_ids(user):
    return {e.course_id for e in Enrollment.query.filter_by(user_id=user.id)}


def course_progress(user):
    done = {p.lesson_id for p in Progress.query.filter_by(user_id=user.id, status="completed")}
    rows = []
    enrolled = enrolled_course_ids(user)
    for c in Course.query.filter_by(is_published=True).order_by(Course.id).all():
        if c.id not in enrolled:
            continue
        ids = [l.id for t in c.topics for l in t.lessons]
        n = sum(1 for i in ids if i in done)
        rows.append({"course": c, "done": n, "total": len(ids), "pct": round(100 * n / len(ids)) if ids else 0})
    return rows


def weak_topics(user):
    """Rule-based: a topic is weak if it has 2+ failed graded attempts and >= 50% failure rate."""
    failed = func.sum(case((Submission.status != "Accepted", 1), else_=0))
    q = (db.session.query(Topic.title, func.count(Submission.id), failed)
         .join(Challenge, Challenge.topic_id == Topic.id).join(Submission, Submission.challenge_id == Challenge.id)
         .filter(Submission.user_id == user.id, Submission.is_run_only.is_(False)).group_by(Topic.id))
    return [{"topic": t, "attempts": n, "failed": int(f)} for t, n, f in q if f >= 2 and f / n >= 0.5]


def daily_activity(user, days=7):
    start = date.today() - timedelta(days=days - 1)
    counts = {start + timedelta(i): 0 for i in range(days)}
    for (ts,) in db.session.query(Submission.created_at).filter(
            Submission.user_id == user.id, Submission.is_run_only.is_(False), Submission.created_at >= start):
        counts[ts.date()] = counts.get(ts.date(), 0) + 1
    for (ts,) in db.session.query(Progress.completed_at).filter(
            Progress.user_id == user.id, Progress.completed_at >= start):
        counts[ts.date()] = counts.get(ts.date(), 0) + 1
    return {"labels": [d.strftime("%a %d") for d in sorted(counts)], "data": [counts[d] for d in sorted(counts)]}


def dashboard_stats(user):
    from app.services.recommendation_service import recommend
    graded = _graded(user)
    total = graded.count()
    accepted = graded.filter_by(status="Accepted").count()
    solved_ids = [r[0] for r in db.session.query(Submission.challenge_id).distinct().filter(
        Submission.user_id == user.id, Submission.is_run_only.is_(False), Submission.status == "Accepted")]
    return {
        "points": user.total_points, "streak": user.current_streak,
        "solved": len(solved_ids),
        "success_rate": round(100 * accepted / total) if total else None,
        "courses": course_progress(user), "weak": weak_topics(user),
        "recent": graded.order_by(Submission.created_at.desc()).limit(5).all(),
        "recs": recommend(user),
        "recommended": Challenge.query.filter(Challenge.is_published.is_(True), ~Challenge.id.in_(solved_ids))
                       .order_by(Challenge.points).limit(3).all(),
        "achievements": UserAchievement.query.filter_by(user_id=user.id)
                        .order_by(UserAchievement.earned_at.desc()).limit(3).all(),
        "activity": daily_activity(user),
    }
