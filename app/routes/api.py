from flask import Blueprint, jsonify, request, session
from flask_login import current_user
from app.extensions import db, limiter
from app.models import Challenge, Submission
from app.services.evaluation_service import evaluate
from app.services.scoring_service import award_points
from app.services.streak_service import update_streak
from app.services.similarity_service import check_submission
from app.services.achievement_service import check_and_award

bp = Blueprint("api", __name__, url_prefix="/api")
MAX_CODE = 50_000


def _parse():
    """Validate the request body. Returns (challenge, source, error_response)."""
    if not current_user.is_authenticated:
        return None, None, (jsonify(error="Please log in."), 401)
    data = request.get_json(silent=True) or {}
    cid, source = data.get("challenge_id"), data.get("source_code")
    if not isinstance(cid, int) or not isinstance(source, str) or not source.strip():
        return None, None, (jsonify(error="Invalid request."), 400)
    if len(source) > MAX_CODE:
        return None, None, (jsonify(error="Code is too long (50,000 characters max)."), 400)
    challenge = db.session.get(Challenge, cid)
    if not challenge or not challenge.is_published:
        return None, None, (jsonify(error="Challenge not found."), 404)
    return challenge, source, None


@bp.route("/run", methods=["POST"])
@limiter.limit("20 per minute")
def run():
    """Sample (visible) tests only. Nothing is saved and no points are given."""
    challenge, source, err = _parse()
    if err:
        return err
    return jsonify(evaluate(challenge, source, include_hidden=False))


@bp.route("/submit", methods=["POST"])
@limiter.limit("15 per minute")
def submit():
    challenge, source, err = _parse()
    if err:
        return err
    res = evaluate(challenge, source, include_hidden=True)
    sub = Submission(user_id=current_user.id, challenge_id=challenge.id, source_code=source, language="cpp",
                     status=res["status"], passed_tests=res["passed"], total_tests=res["total"],
                     time_ms=res["time_ms"], memory_kb=res["memory_kb"])
    db.session.add(sub)
    res["points_awarded"] = award_points(current_user, challenge, sub)
    res["new_achievements"] = []
    if res["status"] == "Accepted":
        update_streak(current_user)
        check_submission(sub)  # silent flag for admin review only
        res["new_achievements"] = check_and_award(current_user)
    db.session.commit()
    res["submission_id"] = sub.id
    return jsonify(res)


@bp.route("/submissions")
def submissions():
    if not current_user.is_authenticated:
        return jsonify(error="Please log in."), 401
    q = Submission.query.filter_by(user_id=current_user.id, is_run_only=False)  # ownership
    cid = request.args.get("challenge_id", type=int)
    if cid:
        q = q.filter_by(challenge_id=cid)
    rows = q.order_by(Submission.created_at.desc()).limit(20).all()
    return jsonify([{"id": s.id, "status": s.status, "passed": s.passed_tests, "total": s.total_tests,
                     "time_ms": s.time_ms, "created_at": s.created_at.isoformat()} for s in rows])


HINT_LABELS = {1: "Concept hint", 2: "Approach hint", 3: "Pseudocode hint"}


@bp.route("/hints/<int:challenge_id>/next", methods=["POST"])
@limiter.limit("30 per minute")
def next_hint(challenge_id):
    """Hints unlock one level at a time (concept, approach, pseudocode). Never the full solution."""
    if not current_user.is_authenticated:
        return jsonify(error="Please log in."), 401
    challenge = db.session.get(Challenge, challenge_id)
    if not challenge or not challenge.is_published:
        return jsonify(error="Challenge not found."), 404
    unlocked = dict(session.get("hints", {}))
    level = unlocked.get(str(challenge_id), 0) + 1
    hint = next((h for h in challenge.hints if h.level == level), None)
    if not hint:
        return jsonify(error="No more hints for this challenge."), 404
    unlocked[str(challenge_id)] = level
    session["hints"] = unlocked
    return jsonify(level=level, label=HINT_LABELS[level], content=hint.content,
                   has_more=any(h.level > level for h in challenge.hints))
