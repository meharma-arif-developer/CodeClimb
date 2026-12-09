"""Basic similarity check on accepted submissions. It only FLAGS for human review;
nothing is shown to the student and nobody is accused automatically."""
import re
from difflib import SequenceMatcher
from app.models import Submission

THRESHOLD, MIN_TOKENS, MAX_COMPARE = 0.9, 25, 50


def _tokens(code):
    code = re.sub(r"//.*|/\*.*?\*/", "", code, flags=re.S)  # comments and spacing do not matter
    return re.findall(r"\w+|[^\w\s]", code.lower())


def best_match(sub):
    mine = _tokens(sub.source_code)
    if len(mine) < MIN_TOKENS:  # tiny solutions are naturally identical
        return None, 0.0
    others = (Submission.query.filter(Submission.challenge_id == sub.challenge_id, Submission.user_id != sub.user_id,
                                      Submission.is_run_only.is_(False), Submission.status == "Accepted")
              .order_by(Submission.id.desc()).limit(MAX_COMPARE).all())
    best, score = None, 0.0
    for o in others:
        theirs = _tokens(o.source_code)
        if len(theirs) < MIN_TOKENS:
            continue
        m = SequenceMatcher(None, mine, theirs, autojunk=False)
        if m.real_quick_ratio() < score or m.quick_ratio() < score:
            continue
        r = m.ratio()
        if r > score:
            best, score = o, r
    return best, score


def check_submission(sub):
    _, score = best_match(sub)
    sub.similarity_score = round(score, 3)
    if score >= THRESHOLD:
        sub.flagged_for_review, sub.review_status = True, "pending"
