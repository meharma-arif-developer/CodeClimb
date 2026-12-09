from app.models import Submission


def award_points(user, challenge, submission):
    """Points only for the first accepted graded submission per user+challenge."""
    if submission.status != "Accepted":
        return 0
    already = Submission.query.filter(Submission.user_id == user.id, Submission.challenge_id == challenge.id,
                                      Submission.points_awarded.is_(True)).first()
    if already:
        return 0
    submission.points_awarded = True
    user.total_points += challenge.points
    return challenge.points
