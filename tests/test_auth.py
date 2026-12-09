from app.extensions import db
from app.models import User
from app.models.user import ROLE_ADMIN
from app.services.email_service import make_reset_token
from tests.conftest import register, login


def test_register_creates_hashed_student(client):
    r = register(client)
    assert r.status_code == 302
    u = User.query.filter_by(email="alice@example.com").first()
    assert u.role == "student" and u.password_hash != "secret123" and u.check_password("secret123")


def test_register_cannot_set_admin_role(client):
    client.post("/register", data={"username": "eve", "email": "e@x.com", "password": "secret123",
                                   "confirm": "secret123", "role": "admin"})
    assert User.query.filter_by(username="eve").first().role == "student"


def test_register_rejects_duplicates_and_weak_passwords(client):
    register(client)
    assert b"already registered" in register(client, username="bob").data
    assert b"letter and one number" in register(client, "carl", "c@x.com", "onlyletters").data


def test_login_logout_flow(client):
    register(client)
    assert login(client).headers["Location"].endswith("/student/dashboard")
    assert client.get("/student/dashboard").status_code == 200
    client.post("/logout")
    assert client.get("/student/dashboard").status_code == 302


def test_wrong_password_rejected(client):
    register(client)
    assert b"Invalid email or password" in login(client, password="nope12345").data


def test_open_redirect_blocked(client):
    register(client)
    r = client.post("/login?next=//evil.com", data={"email": "alice@example.com", "password": "secret123"})
    assert "evil.com" not in r.headers["Location"]


def test_student_blocked_from_admin(client):
    assert client.get("/admin/dashboard").status_code == 302  # anonymous -> login
    register(client); login(client)
    assert client.get("/admin/dashboard").status_code == 403


def test_admin_can_access_admin(client):
    u = User(username="root", email="root@x.com", role=ROLE_ADMIN)
    u.set_password("adminpass1"); db.session.add(u); db.session.commit()
    login(client, "root@x.com", "adminpass1")
    assert client.get("/admin/dashboard").status_code == 200


def test_create_admin_cli(app):
    r = app.test_cli_runner().invoke(args=["create-admin", "--username", "boss", "--email", "b@x.com"],
                                     input="adminpass1\nadminpass1\n")
    assert r.exit_code == 0
    assert User.query.filter_by(username="boss").first().is_admin


def test_password_reset_is_single_use(client):
    register(client)
    user = User.query.first()
    token = make_reset_token(user)
    client.post(f"/reset-password/{token}", data={"password": "newpass123", "confirm": "newpass123"})
    assert login(client, password="newpass123").status_code == 302
    assert client.get(f"/reset-password/{token}").status_code == 302  # token now dead


def test_forgot_password_does_not_reveal_accounts(client):
    r = client.post("/forgot-password", data={"email": "ghost@x.com"}, follow_redirects=True)
    assert b"If that email is registered" in r.data
