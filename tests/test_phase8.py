from datetime import datetime, timedelta, timezone
import pytest
from app.extensions import db
from app.models import User, Submission, Challenge, Assessment, AssessmentQuestion, AssessmentAttempt
from app.models.user import ROLE_ADMIN
from app.services.seed_service import seed_cpp_course, seed_challenges
from app.services.similarity_service import check_submission
from tests.conftest import register, login

CODE = "#include <iostream>\nusing namespace std;\nint main(){int a,b;cin>>a>>b;int total=a+b;cout<<total<<endl;return 0;}"
now = lambda: datetime.now(timezone.utc).replace(tzinfo=None)


def mkuser(name, role="student", **kw):
    u = User(username=name, email=f"{name}@x.com", role=role, **kw); u.set_password("secret123")
    db.session.add(u); db.session.commit(); return u


def mksub(u, code=CODE, status="Accepted", cid=2, **kw):
    s = Submission(user_id=u.id, challenge_id=cid, source_code=code, status=status, **kw)
    db.session.add(s); db.session.commit(); return s


@pytest.fixture
def seeded(app):
    seed_cpp_course(); seed_challenges()


def test_similarity_flags_only_other_users_similar_code(seeded):
    a, b = mkuser("a"), mkuser("b")
    first = mksub(a); check_submission(first); assert not first.flagged_for_review
    copy = mksub(b, CODE.replace("total", "sum") + "\n// my comment"); check_submission(copy)
    assert copy.flagged_for_review and copy.review_status == "pending" and copy.similarity_score >= 0.9


def test_same_user_resubmission_is_never_flagged(seeded):
    a = mkuser("a"); mksub(a)
    again = mksub(a); check_submission(again)
    assert not again.flagged_for_review


def test_similarity_ignores_different_and_tiny_code(seeded):
    a, b = mkuser("a"), mkuser("b")
    mksub(a)
    diff = mksub(b, "#include <iostream>\nint main(){long long x,y;std::cin>>y>>x;for(int i=0;i<1;i++){std::cout<<x+y;}return 0;}"); check_submission(diff)
    tiny = mksub(b, "int main(){}"); check_submission(tiny)
    assert not diff.flagged_for_review and not tiny.flagged_for_review


def test_admin_review_flow_and_student_blocked(app, client, seeded):
    a, b = mkuser("a"), mkuser("b"); mksub(a)
    s = mksub(b); check_submission(s); db.session.commit()
    register(client, "stu", "stu@e.com"); login(client, "stu@e.com")
    assert client.get("/admin/similarity").status_code == 403
    assert client.post(f"/admin/similarity/{s.id}/review", data={"decision": "cleared"}).status_code == 403
    client.post("/logout")
    adm = mkuser("root", ROLE_ADMIN); login(client, "root@x.com")
    assert client.get(f"/admin/similarity/{s.id}").status_code == 200
    assert client.post(f"/admin/similarity/{s.id}/review", data={"decision": "accuse"}).status_code == 400
    client.post(f"/admin/similarity/{s.id}/review", data={"decision": "cleared"})
    assert db.session.get(Submission, s.id).review_status == "cleared" and db.session.get(Submission, s.id).reviewed_by == adm.id


def test_leaderboard_respects_privacy(client, app):
    mkuser("shown", total_points=50, show_on_leaderboard=True)
    mkuser("privateone", total_points=999)
    mkuser("boss", ROLE_ADMIN, total_points=5000, show_on_leaderboard=True)
    register(client); login(client)
    html = client.get("/student/leaderboard").data
    assert b"shown" in html and b"privateone" not in html and b"boss" not in html


@pytest.fixture
def exam(app, client, seeded):
    a = Assessment(title="Midterm", duration_min=30, randomize=True, is_published=True)
    a.questions += [AssessmentQuestion(challenge_id=i) for i in (1, 2, 3, 4)]
    db.session.add(a); db.session.commit()
    register(client); login(client)
    return a


def test_assessment_start_once_and_stable_random_order(client, exam):
    client.post(f"/student/assessments/{exam.id}/start"); client.post(f"/student/assessments/{exam.id}/start")
    assert AssessmentAttempt.query.count() == 1
    import re
    order = lambda: re.findall(rb"\d\. ([A-Za-z ]+)<span", client.get(f"/student/assessments/{exam.id}").data)
    assert len(order()) == 4 and order() == order()  # same order on every reload
    assert b"Time left" in client.get(f"/student/assessments/{exam.id}").data


def test_assessment_scores_only_solutions_inside_window(client, exam):
    u = User.query.first()
    mksub(u, cid=1, created_at=now() - timedelta(hours=5))  # before start: must not count
    client.post(f"/student/assessments/{exam.id}/start")
    mksub(u, cid=2); mksub(u, cid=3, status="Wrong Answer")
    client.post(f"/student/assessments/{exam.id}/finish")
    att = AssessmentAttempt.query.first()
    assert (att.score, att.total) == (1, 4) and att.submitted_at is not None


def test_expired_attempt_is_auto_finished(client, exam):
    client.post(f"/student/assessments/{exam.id}/start")
    att = AssessmentAttempt.query.first(); att.started_at = now() - timedelta(minutes=45); db.session.commit()
    assert b"Finished" in client.get(f"/student/assessments/{exam.id}").data
    assert AssessmentAttempt.query.first().submitted_at is not None


def test_closed_or_unpublished_assessment_cannot_start(client, exam):
    exam.deadline = now() - timedelta(minutes=1); db.session.commit()
    client.post(f"/student/assessments/{exam.id}/start")
    assert AssessmentAttempt.query.count() == 0
    exam.deadline, exam.is_published = None, False; db.session.commit()
    assert client.post(f"/student/assessments/{exam.id}/start").status_code == 404


def test_admin_can_create_assessment_with_deadline(app, client, seeded):
    mkuser("root", ROLE_ADMIN); login(client, "root@x.com")
    data = {"title": "Quiz", "duration_min": "20", "deadline": "2030-01-05T10:30", "randomize": "on"}
    assert client.post("/admin/assessments/new", data=data).status_code == 302
    assert Assessment.query.first().deadline == datetime(2030, 1, 5, 10, 30)
    assert client.post("/admin/assessments/new", data={**data, "deadline": "tomorrow"}).status_code == 400
    assert client.post("/admin/assessments/new", data={**data, "duration_min": "1"}).status_code == 400
    assert client.get("/admin/assessment-questions").status_code == 200
