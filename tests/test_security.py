import pytest
from app import create_app
from app.extensions import db, limiter
from app.models import User, Course, Challenge
from app.models.user import ROLE_ADMIN
from app.services.seed_service import seed_cpp_course, seed_challenges
from config import TestConfig
from tests.conftest import register, login


class CsrfConfig(TestConfig):
    WTF_CSRF_ENABLED = True


class LimitConfig(TestConfig):
    RATELIMIT_ENABLED = True


def make_client(cfg):
    app = create_app(cfg)
    ctx = app.app_context(); ctx.push(); db.create_all()
    return app, app.test_client(), ctx


def test_csrf_enforced_on_forms_api_and_admin():
    app, c, ctx = make_client(CsrfConfig)
    try:
        for url in ("/login", "/register", "/logout", "/api/submit", "/api/run", "/admin/courses/new", "/student/settings"):
            assert c.post(url, data={}).status_code == 400, url
    finally:
        db.session.remove(); db.drop_all(); ctx.pop()


def test_login_rate_limit_returns_429():
    app, c, ctx = make_client(LimitConfig)
    try:
        codes = [c.post("/login", data={"email": "a@b.com", "password": "x"}).status_code for _ in range(12)]
        assert 429 in codes and codes[0] != 429
    finally:
        limiter.reset(); db.session.remove(); db.drop_all(); ctx.pop()


def test_security_headers_and_cookie_flags(client, app):
    r = client.get("/")
    assert r.headers["X-Content-Type-Options"] == "nosniff" and r.headers["X-Frame-Options"] == "DENY"
    assert app.config["SESSION_COOKIE_HTTPONLY"] and app.config["SESSION_COOKIE_SAMESITE"] == "Lax"


def test_html_is_escaped_not_executed(client, app):
    seed_cpp_course()
    c = Course.query.first(); c.title = "<script>alert(1)</script>"; db.session.commit()
    html = client.get("/courses").data
    assert b"<script>alert(1)" not in html and b"&lt;script&gt;alert(1)" in html


def test_sql_injection_strings_are_inert(client, app):
    register(client)
    assert b"Invalid" in login(client, "' OR 1=1 --", "x").data or login(client, "' OR 1=1 --", "x").status_code == 200
    u = User(username="root", email="root@x.com", role=ROLE_ADMIN); u.set_password("adminpass1")
    db.session.add(u); db.session.commit()
    client.post("/logout"); login(client, "root@x.com", "adminpass1")
    r = client.get("/admin/students", query_string={"q": "%' OR '1'='1"})
    assert r.status_code == 200 and b"alice" not in r.data
    assert User.query.count() == 2


def test_passwords_never_stored_or_shown_in_plain_text(client):
    register(client)
    assert "secret123" not in User.query.first().password_hash
    assert b"secret123" not in client.get("/student/profile").data if login(client).status_code else True


def test_hidden_cases_absent_from_every_student_facing_response(client, app):
    seed_cpp_course(); seed_challenges()
    register(client); login(client)
    checked = 0
    for ch in Challenge.query.all():
        public = " ".join([ch.title, ch.description, ch.constraints] + [t.input_data + " " + t.expected_output for t in ch.visible_test_cases])
        page = client.get(f"/student/challenges/{ch.slug}").data
        for t in ch.test_cases:
            for secret in (t.expected_output, t.input_data):
                if t.is_hidden and len(secret.strip()) >= 5 and secret not in public:  # values that are not already public
                    checked += 1
                    assert secret.encode() not in page, (ch.slug, secret)
    assert checked >= 5  # long, distinctive hidden values were really checked
