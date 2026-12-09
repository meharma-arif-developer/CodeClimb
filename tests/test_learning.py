from datetime import date
import pytest
from app.extensions import db
from app.models import Submission, User, UserAchievement, Challenge
from app.services import judge0_service
from app.services.achievement_service import check_and_award
from app.services.recommendation_service import recommend
from app.services.seed_service import seed_cpp_course, seed_challenges, seed_achievements
from app.services.streak_service import update_streak
from tests.conftest import register, login


@pytest.fixture
def seeded(app, client, monkeypatch):
    seed_cpp_course(); seed_challenges(); seed_achievements()
    monkeypatch.setattr(judge0_service, "run_one", lambda *a, **k: {
        "status_id": 3, "stdout": "Hello, World!", "stderr": "", "compile_output": "", "time_ms": 1, "memory_kb": 1})
    register(client); login(client)
    return User.query.first()


def test_streak_rules(app):
    u = User(username="s", email="s@x.com", password_hash="x"); db.session.add(u); db.session.commit()
    update_streak(u, date(2026, 1, 1)); update_streak(u, date(2026, 1, 1))
    assert u.current_streak == 1
    update_streak(u, date(2026, 1, 2)); assert u.current_streak == 2
    update_streak(u, date(2026, 1, 5)); assert (u.current_streak, u.longest_streak) == (1, 2)


def test_achievements_awarded_once(seeded):
    seeded.total_points = 100
    assert "Century" in check_and_award(seeded)
    db.session.commit()
    assert check_and_award(seeded) == []
    assert UserAchievement.query.filter_by(user_id=seeded.id).count() == 1


def test_accepted_submission_updates_streak_and_achievements(client, seeded):
    r = client.post("/api/submit", json={"challenge_id": 1, "source_code": "x"}).get_json()
    assert r["status"] == "Accepted" and "First Solve" in r["new_achievements"]
    u = User.query.first()
    assert u.current_streak == 1 and u.total_points == 10


def test_lesson_completion_counts_as_activity(client, seeded):
    client.post("/lessons/1/complete")
    assert User.query.first().current_streak == 1
    assert UserAchievement.query.count() == 1  # First Lesson


def test_hints_are_progressive(client, seeded):
    levels = [client.post("/api/hints/1/next").get_json()["level"] for _ in range(3)]
    assert levels == [1, 2, 3]
    assert client.post("/api/hints/1/next").status_code == 404
    assert b"Concept hint" in client.get("/student/challenges/hello-world").data


def test_hints_need_login(client, seeded):
    client.post("/logout")
    assert client.post("/api/hints/1/next").status_code == 401


def _sub(u, cid, status):
    db.session.add(Submission(user_id=u.id, challenge_id=cid, source_code="x", status=status)); db.session.commit()


def test_recommend_weak_topic_and_retry(seeded):
    even = Challenge.query.filter_by(slug="even-or-odd").first()
    _sub(seeded, even.id, "Wrong Answer"); _sub(seeded, even.id, "Wrong Answer")
    recs = recommend(seeded)
    assert any(r["url"].startswith("/lessons/") for r in recs)
    assert any("Try again" in r["reason"] or "easier" in r["reason"] for r in recs)


def test_recommend_harder_after_three_successes(seeded):
    for slug in ("hello-world", "add-two-numbers", "positive-negative-or-zero"):
        _sub(seeded, Challenge.query.filter_by(slug=slug).first().id, "Accepted")
    assert any("harder" in r["reason"] for r in recommend(seeded))


def test_dashboard_renders_recommendations(client, seeded):
    assert b"Next up for you" in client.get("/student/dashboard").data
