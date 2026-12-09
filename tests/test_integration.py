"""One full student journey plus the admin's view of it (Judge0 replaced by a fake runner)."""
from app.extensions import db
from app.models import User, Submission
from app.models.user import ROLE_ADMIN
from app.services import judge0_service
from app.services.seed_service import seed_cpp_course, seed_challenges, seed_achievements
from tests.conftest import register, login


def test_full_journey(app, client, monkeypatch):
    seed_cpp_course(); seed_challenges(); seed_achievements()
    state = {"out": "Hello, World!"}
    monkeypatch.setattr(judge0_service, "run_one", lambda *a, **k: {
        "status_id": 3, "stdout": state["out"], "stderr": "", "compile_output": "", "time_ms": 4, "memory_kb": 900})
    register(client); login(client)
    client.post("/lessons/1/complete")                                           # learn
    bad = client.post("/api/submit", json={"challenge_id": 1, "source_code": "x"}).get_json()
    state["out"] = "Hello, World!"
    assert bad["status"] == "Accepted"                                           # code
    again = client.post("/api/submit", json={"challenge_id": 1, "source_code": "x"}).get_json()
    assert again["points_awarded"] == 0                                          # no duplicate points
    dash = client.get("/student/dashboard").data
    assert b"10" in dash and b"1 days" in dash                                   # real stats on the dashboard
    assert b"First Solve" in client.get("/student/achievements").data
    client.post("/logout")
    a = User(username="root", email="root@x.com", role=ROLE_ADMIN); a.set_password("adminpass1")
    db.session.add(a); db.session.commit(); login(client, "root@x.com", "adminpass1")
    assert b"alice" in client.get("/admin/reports").data
    assert Submission.query.count() == 2 and b"Accepted" in client.get("/admin/submissions").data
