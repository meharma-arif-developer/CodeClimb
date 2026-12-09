"""Rule-based Mistake-to-Mastery recommendations (no machine learning)."""
from app.extensions import db
from app.models import Challenge, Submission, Topic
from app.services import stats_service


def _solved_ids(user):
    return {r[0] for r in db.session.query(Submission.challenge_id).filter(
        Submission.user_id == user.id, Submission.is_run_only.is_(False), Submission.status == "Accepted")}


def _challenge_rec(c, reason):
    return {"title": c.title, "reason": reason, "url": f"/student/challenges/{c.slug}"}


def recommend(user, limit=4):
    solved, recs = _solved_ids(user), []
    unsolved = Challenge.query.filter(Challenge.is_published.is_(True), ~Challenge.id.in_(solved))
    # Rule 1: weak topic -> revise the lesson, then try an easier challenge in that topic
    for w in stats_service.weak_topics(user):
        topic = Topic.query.filter_by(title=w["topic"]).first()
        if topic and topic.lessons:
            recs.append({"title": f"Review: {topic.title}", "url": f"/lessons/{topic.lessons[0].id}",
                         "reason": f"{w['failed']} of {w['attempts']} attempts in this topic failed."})
        easy = unsolved.filter(Challenge.topic_id == topic.id, Challenge.difficulty == "Easy").order_by(Challenge.points).first() if topic else None
        if easy:
            recs.append(_challenge_rec(easy, "An easier challenge to rebuild confidence."))
    # Rule 2: three accepted in a row -> advance to a harder challenge
    last3 = Submission.query.filter_by(user_id=user.id, is_run_only=False).order_by(Submission.created_at.desc(), Submission.id.desc()).limit(3).all()
    if len(last3) == 3 and all(s.status == "Accepted" for s in last3):
        hard = unsolved.filter(Challenge.difficulty.in_(["Medium", "Hard"])).order_by(Challenge.points).first()
        if hard:
            recs.append(_challenge_rec(hard, "You are on a roll: try a harder challenge."))
    # Rule 3: retry unsolved challenges you already attempted
    tried = {r[0] for r in db.session.query(Submission.challenge_id).filter(
        Submission.user_id == user.id, Submission.is_run_only.is_(False))} - solved
    for c in unsolved.filter(Challenge.id.in_(tried)).limit(2):
        recs.append(_challenge_rec(c, "You attempted this one. Try again."))
    # Fallback: next unsolved challenge
    if not recs:
        for c in unsolved.order_by(Challenge.points).limit(2):
            recs.append(_challenge_rec(c, "Next up for you."))
    seen, out = set(), []
    for r in recs:
        if r["url"] not in seen:
            seen.add(r["url"]); out.append(r)
    return out[:limit]
