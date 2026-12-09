import smtplib
from datetime import datetime
from app.extensions import db
from app.models import User, Assessment, AssessmentAttempt
from app.models.user import ROLE_ADMIN
from app.routes.admin import _csv_safe
from tests.conftest import register, login


def mkadmin(client):
    a = User(username="root", email="root@x.com", role=ROLE_ADMIN); a.set_password("adminpass1")
    db.session.add(a); db.session.commit(); login(client, "root@x.com", "adminpass1")


def test_change_password(client):
    register(client); login(client)
    url = "/student/profile"
    assert b"Current password is wrong" in client.post(url, data={"current": "bad", "password": "newpass123", "confirm": "newpass123"}).data
    assert b"letter and one number" in client.post(url, data={"current": "secret123", "password": "onlyletters", "confirm": "onlyletters"}).data
    assert client.post(url, data={"current": "secret123", "password": "newpass123", "confirm": "newpass123"}).status_code == 302
    client.post("/logout")
    assert login(client, password="newpass123").status_code == 302


def test_csv_export_admin_only_and_formula_safe(client):
    register(client); login(client)
    assert client.get("/admin/reports.csv").status_code == 403
    client.post("/logout"); mkadmin(client)
    r = client.get("/admin/reports.csv")
    assert r.status_code == 200 and r.mimetype == "text/csv" and b"alice" in r.data
    assert _csv_safe("=HYPERLINK(1)") == "'=HYPERLINK(1)" and _csv_safe("+1") == "'+1" and _csv_safe("ok") == "ok"


def test_admin_sees_assessment_attempts(client):
    register(client)
    a = Assessment(title="Exam", is_published=True); db.session.add(a); db.session.commit()
    db.session.add(AssessmentAttempt(user_id=User.query.first().id, assessment_id=a.id, score=3, total=4, submitted_at=datetime(2030, 1, 1, 12, 0))); db.session.commit()
    client.post("/logout"); mkadmin(client)
    html = client.get("/admin/assessment-attempts").data
    assert b"alice" in html and b"Exam" in html and b"3/4" in html


class FakeSMTP:
    sent = []
    def __init__(self, *a, **k): pass
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def starttls(self): pass
    def login(self, *a): pass
    def send_message(self, m): FakeSMTP.sent.append(m)


def test_reset_email_sent_through_smtp(app, client, monkeypatch):
    FakeSMTP.sent = []
    monkeypatch.setattr(smtplib, "SMTP", FakeSMTP)
    app.config.update(MAIL_SERVER="smtp.test", MAIL_PORT=587, MAIL_FROM="noreply@codeclimb.test")
    register(client)
    client.post("/forgot-password", data={"email": "alice@example.com"})
    client.post("/forgot-password", data={"email": "ghost@example.com"})
    assert len(FakeSMTP.sent) == 1 and FakeSMTP.sent[0]["To"] == "alice@example.com"
    assert "/reset-password/" in FakeSMTP.sent[0].get_content()


def test_smtp_failure_does_not_break_or_reveal(app, client, monkeypatch):
    class Boom(FakeSMTP):
        def send_message(self, m): raise OSError("down")
    monkeypatch.setattr(smtplib, "SMTP", Boom)
    app.config.update(MAIL_SERVER="smtp.test")
    register(client)
    r = client.post("/forgot-password", data={"email": "alice@example.com"}, follow_redirects=True)
    assert r.status_code == 200 and b"If that email is registered" in r.data


def test_mobile_menu_and_history_panel_present(client, app):
    register(client); login(client)
    assert b'id="sidenav"' in client.get("/student/dashboard").data and b"bootstrap.bundle" in client.get("/").data
    from app.services.seed_service import seed_cpp_course, seed_challenges
    seed_cpp_course(); seed_challenges()
    assert b'id="history"' in client.get("/student/challenges/hello-world").data
