import pytest
from app.extensions import db
from app.models import User, Course, Challenge, Submission, TestCase
from app.models.user import ROLE_ADMIN
from app.services.seed_service import seed_cpp_course, seed_challenges
from tests.conftest import register, login

URLS = ["/admin/dashboard", "/admin/students", "/admin/courses", "/admin/topics", "/admin/lessons",
        "/admin/challenges", "/admin/test-cases", "/admin/hints", "/admin/achievements",
        "/admin/submissions", "/admin/reports", "/admin/courses/new"]


@pytest.fixture
def admin(app, client):
    seed_cpp_course(); seed_challenges()
    u = User(username="root", email="root@x.com", role=ROLE_ADMIN); u.set_password("adminpass1")
    db.session.add(u); db.session.commit()
    login(client, "root@x.com", "adminpass1")
    return client


@pytest.mark.parametrize("url", URLS)
def test_student_forbidden_everywhere(client, url):
    assert client.get(url).status_code == 302  # anonymous -> login
    register(client); login(client)
    assert client.get(url).status_code == 403
    assert client.post(url.replace("/new", "") + "/new", data={}).status_code in (403, 404)


@pytest.mark.parametrize("url", URLS)
def test_admin_pages_load(admin, url):
    assert admin.get(url).status_code == 200


def test_course_crud_and_validation(admin):
    good = {"title": "Python", "slug": "python-101", "language": "Python", "difficulty": "Beginner", "is_published": "on"}
    assert admin.post("/admin/courses/new", data=good).status_code == 302
    c = Course.query.filter_by(slug="python-101").first()
    assert c and c.is_published
    assert admin.post("/admin/courses/new", data={**good, "slug": "Bad Slug!"}).status_code == 400
    assert b"already exists" in admin.post("/admin/courses/new", data=good).data
    admin.post(f"/admin/courses/{c.id}/edit", data={k: v for k, v in {**good, "title": "Python 2"}.items() if k != "is_published"})
    assert db.session.get(Course, c.id).title == "Python 2" and not db.session.get(Course, c.id).is_published
    admin.post(f"/admin/courses/{c.id}/delete")
    assert db.session.get(Course, c.id) is None


def test_hidden_test_case_creation_and_range_validation(admin):
    ch = Challenge.query.first()
    data = {"challenge_id": ch.id, "input_data": "1", "expected_output": "1", "is_hidden": "on", "order_index": "9"}
    assert admin.post("/admin/test-cases/new", data=data).status_code == 302
    assert TestCase.query.filter_by(challenge_id=ch.id, order_index=9).first().is_hidden is True
    assert admin.post("/admin/test-cases/new", data={**data, "order_index": "-5"}).status_code == 400
    assert admin.post("/admin/test-cases/new", data={**data, "challenge_id": "99999"}).status_code == 400


def test_content_with_submissions_cannot_be_deleted(admin):
    ch = Challenge.query.first()
    db.session.add(Submission(user_id=User.query.first().id, challenge_id=ch.id, source_code="x", status="Accepted"))
    db.session.commit()
    admin.post(f"/admin/challenges/{ch.id}/delete")
    assert db.session.get(Challenge, ch.id) is not None
    course = Course.query.first()
    admin.post(f"/admin/courses/{course.id}/delete")
    assert db.session.get(Course, course.id) is not None


def test_disable_student_blocks_login_and_admins_protected(app, client):
    register(client, "bob", "bob@x.com")
    client.post("/logout")
    a = User(username="root", email="root@x.com", role=ROLE_ADMIN); a.set_password("adminpass1")
    db.session.add(a); db.session.commit()
    login(client, "root@x.com", "adminpass1")
    bob = User.query.filter_by(username="bob").first()
    client.post(f"/admin/students/{bob.id}/toggle")
    assert client.post(f"/admin/students/{a.id}/toggle").status_code == 403
    client.post("/logout")
    assert b"Invalid email or password" in login(client, "bob@x.com").data


def test_reports_show_real_numbers(admin):
    ch = Challenge.query.first()
    st = User(username="stu", email="stu@x.com"); st.set_password("secret123")
    db.session.add(st); db.session.commit()
    db.session.add(Submission(user_id=st.id, challenge_id=ch.id, source_code="x", status="Accepted"))
    db.session.commit()
    assert b"100%" in admin.get("/admin/reports").data
