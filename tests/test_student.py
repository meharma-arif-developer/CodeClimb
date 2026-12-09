from datetime import datetime, timezone
import pytest
from app.extensions import db
from app.models import Course, Topic, Challenge, Submission, User
from app.services.stats_service import dashboard_stats
from tests.conftest import register, login


@pytest.fixture
def setup(app, client):
    c = Course(title="C", slug="c", language="C++", is_published=True)
    t = Topic(title="Loops", order_index=1); c.topics.append(t)
    ch = Challenge(title="Sum", slug="sum", description="d", points=10)
    t.challenges.append(ch)
    db.session.add(c); db.session.commit()
    register(client); login(client)
    return User.query.first(), ch


def _sub(u, ch, status, run_only=False):
    db.session.add(Submission(user_id=u.id, challenge_id=ch.id, source_code="x", status=status, is_run_only=run_only))
    db.session.commit()


def test_new_student_sees_empty_states(client, setup):
    r = client.get("/student/dashboard")
    assert r.status_code == 200 and b"No submissions yet" in r.data and b"No attempts yet" in r.data


def test_stats_come_from_database(setup):
    u, ch = setup
    for s in ("Wrong Answer", "Wrong Answer", "Accepted"): _sub(u, ch, s)
    _sub(u, ch, "Accepted", run_only=True)  # run-only must not count
    s = dashboard_stats(u)
    assert s["solved"] == 1 and s["success_rate"] == 33 and sum(s["activity"]["data"]) == 3
    assert s["weak"] == [{"topic": "Loops", "attempts": 3, "failed": 2}]


def test_all_student_pages_load(client, setup):
    for p in ("dashboard", "courses", "practice", "submissions", "progress", "achievements", "profile", "settings"):
        assert client.get(f"/student/{p}").status_code == 200


def test_pages_require_login(app):
    c = app.test_client()
    assert c.get("/student/submissions").status_code == 302


def test_submissions_page_shows_only_own(client, app, setup):
    u, ch = setup
    other = User(username="bob", email="b@x.com"); other.set_password("secret123")
    db.session.add(other); db.session.commit()
    _sub(other, ch, "Runtime Error")
    assert b"Runtime Error" not in client.get("/student/submissions").data


def test_settings_save(client, setup):
    client.post("/student/settings", data={"paste_restriction": "on"})
    u = User.query.first()
    assert u.paste_restriction is True and u.show_on_leaderboard is False
