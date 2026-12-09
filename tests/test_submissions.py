import json
import pytest
from app.extensions import db
from app.models import Course, Topic, Challenge, TestCase, Submission, User
from app.services import judge0_service
from app.services.evaluation_service import normalize
from app.services.seed_service import seed_cpp_course, seed_challenges
from tests.conftest import register, login

MODE = {"v": "ok"}


def fake_run(source, stdin, tl, mem, language="cpp"):
    base = {"status_id": 3, "stdout": "", "stderr": "", "compile_output": "", "time_ms": 5, "memory_kb": 100}
    if MODE["v"] == "down":
        raise judge0_service.Judge0Error("down")
    if MODE["v"] == "compile":
        return {**base, "status_id": 6, "compile_output": "error: expected ;"}
    if MODE["v"] == "wrong":
        return {**base, "stdout": "0"}
    a, b = map(int, stdin.split())
    return {**base, "stdout": f"{a + b}\n"}


@pytest.fixture
def ch(app, client, monkeypatch):
    MODE["v"] = "ok"
    monkeypatch.setattr(judge0_service, "run_one", fake_run)
    c = Course(title="C", slug="c", language="C++", is_published=True)
    t = Topic(title="T", order_index=1); c.topics.append(t)
    x = Challenge(title="Add", slug="add", description="d", points=10); t.challenges.append(x)
    x.test_cases += [TestCase(input_data="3 4", expected_output="7", is_hidden=False),
                     TestCase(input_data="900000 87654", expected_output="987654", is_hidden=True)]
    db.session.add(c); db.session.commit()
    register(client); login(client)
    return x


def post(client, url, ch, code="int main(){}"):
    return client.post(url, json={"challenge_id": ch.id, "source_code": code})


def test_accept_awards_points_once(client, ch):
    r = post(client, "/api/submit", ch).get_json()
    assert r["status"] == "Accepted" and r["points_awarded"] == 10
    assert post(client, "/api/submit", ch).get_json()["points_awarded"] == 0
    assert User.query.first().total_points == 10 and Submission.query.count() == 2


@pytest.mark.parametrize("mode,status", [("wrong", "Wrong Answer"), ("compile", "Compilation Error"),
                                         ("down", "Internal Execution Error")])
def test_failures_never_accepted_or_scored(client, ch, mode, status):
    MODE["v"] = mode
    r = post(client, "/api/submit", ch).get_json()
    assert r["status"] == status and r["points_awarded"] == 0
    assert User.query.first().total_points == 0


def test_hidden_tests_never_exposed(client, ch):
    for url in ("/api/run", "/api/submit"):
        assert b"987654" not in post(client, url, ch).data
    assert b"987654" not in client.get(f"/student/challenges/{ch.slug}").data
    MODE["v"] = "wrong"
    assert b"987654" not in post(client, "/api/submit", ch).data


def test_run_uses_samples_only_and_saves_nothing(client, ch):
    r = post(client, "/api/run", ch).get_json()
    assert r["total"] == 1 and Submission.query.count() == 0


def test_validation_and_auth(client, ch, app):
    assert post(client, "/api/submit", ch, "x" * 50_001).status_code == 400
    assert client.post("/api/submit", json={"challenge_id": "1", "source_code": "x"}).status_code == 400
    assert client.post("/api/submit", json={"challenge_id": 999, "source_code": "x"}).status_code == 404
    client.post("/logout")
    assert client.post("/api/submit", json={}).status_code == 401
    assert client.get("/api/submissions").status_code == 401


def test_submissions_api_is_owner_only(client, ch):
    post(client, "/api/submit", ch)
    other = User(username="bob", email="b@x.com"); other.set_password("secret123")
    db.session.add(other); db.session.commit()
    db.session.add(Submission(user_id=other.id, challenge_id=ch.id, source_code="x", status="Accepted"))
    db.session.commit()
    assert len(client.get("/api/submissions").get_json()) == 1


def test_normalize():
    assert normalize("a \r\nb\n\n") == "a\nb"


def test_seeded_challenges_are_well_formed(app):
    seed_cpp_course(); assert seed_challenges() == 20 and seed_challenges() == 0
    for c in Challenge.query.all():
        assert any(not t.is_hidden for t in c.test_cases) and any(t.is_hidden for t in c.test_cases)
        assert [h.level for h in c.hints] == [1, 2, 3]
