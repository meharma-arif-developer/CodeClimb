import pytest
from app.extensions import db
from app.models import User
from app.models.user import ROLE_ADMIN
from app.services.seed_service import seed_cpp_course, seed_challenges
from tests.conftest import register, login


def mkadmin(client):
    a = User(username="root", email="root@x.com", role=ROLE_ADMIN); a.set_password("adminpass1")
    db.session.add(a); db.session.commit(); login(client, "root@x.com", "adminpass1")


def test_admin_settings_forbidden_to_students(client):
    register(client); login(client)
    assert client.get("/admin/settings").status_code == 403


def test_contact_page_is_gone(client):
    assert client.get("/contact").status_code == 404 and b"/contact" not in client.get("/").data


def test_home_shows_only_real_statistics(client, app):
    assert b"Coding challenges" not in client.get("/").data  # empty database: no fake numbers
    seed_cpp_course(); seed_challenges()
    html = client.get("/").data
    assert b"Coding challenges" in html and b"Illustrative preview" in html and b"Your learning journey" in html


def test_features_page_and_logo(client):
    html = client.get("/features").data
    assert b"Guided hints" in html and b"Personalised revision" in html and b"<svg" in client.get("/").data


def test_admin_settings_never_leaks_secrets(app, client):
    app.config.update(JUDGE0_BASE_URL="https://j.test", JUDGE0_API_KEY="SUPERSECRETKEY", MAIL_PASSWORD="MAILPASS")
    mkadmin(client)
    html = client.get("/admin/settings").data
    assert b"Configured" in html and b"SUPERSECRETKEY" not in html and b"MAILPASS" not in html


def test_workspace_has_theme_switch(client, app):
    seed_cpp_course(); seed_challenges(); register(client); login(client)
    assert b'id="theme"' in client.get("/student/challenges/hello-world").data
