from flask import Blueprint, render_template, session
from flask_login import login_required, current_user
from app.models import Challenge

bp = Blueprint("challenges", __name__, url_prefix="/student/challenges")


@bp.before_request
@login_required
def _require_login():
    pass


@bp.route("/<slug>")
def workspace(slug):
    c = Challenge.query.filter_by(slug=slug, is_published=True).first_or_404()
    cfg = {"id": c.id, "starter": c.starter_code, "noPaste": current_user.paste_restriction}
    unlocked = session.get("hints", {}).get(str(c.id), 0)
    shown = [h for h in c.hints if h.level <= unlocked]
    return render_template("challenges/workspace.html", c=c, cfg=cfg, samples=c.visible_test_cases, shown_hints=shown)
