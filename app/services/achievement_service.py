from app.extensions import db
from app.models import Achievement, UserAchievement, Submission, Progress


def _metrics(user):
    solved = db.session.query(Submission.challenge_id).filter(
        Submission.user_id == user.id, Submission.is_run_only.is_(False), Submission.status == "Accepted"
    ).distinct().count()
    return {"solved_count": solved, "streak_days": user.longest_streak, "points": user.total_points,
            "lessons_completed": Progress.query.filter_by(user_id=user.id, status="completed").count()}


def check_and_award(user):
    """Awards every newly earned achievement exactly once. Returns their names."""
    m = _metrics(user)
    have = {ua.achievement_id for ua in UserAchievement.query.filter_by(user_id=user.id)}
    new = []
    for a in Achievement.query.all():
        if a.id not in have and m.get(a.rule_type, 0) >= a.rule_value:
            db.session.add(UserAchievement(user_id=user.id, achievement_id=a.id))
            new.append(a.name)
    return new
