import re
import pytest
from app.extensions import db
from app.models import Course, Enrollment, Progress, QuizQuestion, UserAchievement
from app.services.seed_service import seed_cpp_course, seed_challenges, seed_achievements, seed_more_courses
from seeds.web_courses import COURSES
from tests.conftest import register, login


@pytest.fixture
def seeded(app):
    seed_cpp_course(); seed_challenges(); seed_achievements(); assert seed_more_courses() == 8


def test_seed_courses_complete_and_idempotent(seeded):
    assert seed_more_courses() == 0 and Course.query.count() == 9
    for c in Course.query.filter(Course.slug.in_([s["slug"] for s in COURSES])):
        assert len(c.topics) == 3
        for t in c.topics:
            for l in t.lessons:
                assert l.quiz and all(q.correct in "abcd" and len({o for _, o in q.options}) == 4 for q in l.quiz)


def test_enroll_unenroll_flow(client, seeded):
    assert client.post("/courses/html-essentials/enroll").status_code == 302
    assert Enrollment.query.count() == 0  # needs login
    register(client); login(client)
    client.post("/courses/html-essentials/enroll"); client.post("/courses/html-essentials/enroll")
    assert Enrollment.query.count() == 1
    assert b"HTML Essentials" in client.get("/student/courses").data
    assert b"Python Foundations" not in client.get("/student/courses").data
    client.post("/courses/html-essentials/unenroll")
    assert Enrollment.query.count() == 0


def test_completing_a_lesson_enrolls_automatically(client, seeded):
    register(client); login(client)
    lesson = Course.query.filter_by(slug="python-foundations").first().topics[0].lessons[0]
    client.post(f"/lessons/{lesson.id}/complete")
    assert Enrollment.query.count() == 1 and b"Python Foundations" in client.get("/student/dashboard").data


def test_quiz_is_checked_by_server_and_hides_answers(client, seeded):
    register(client); login(client)
    lesson = Course.query.filter_by(slug="html-essentials").first().topics[0].lessons[0]
    q = lesson.quiz[0]
    page = client.get(f"/lessons/{lesson.id}").data.decode()
    assert q.question in page and f'value="{q.correct}"' in page  # radio values exist, but nothing says which is right
    assert "Correct!" not in page and "Not quite" not in page
    wrong = "a" if q.correct != "a" else "b"
    assert b"Not quite" in client.post(f"/lessons/{lesson.id}/quiz", data={f"q{q.id}": wrong}).data
    assert Progress.query.count() == 0
    assert b"Correct!" in client.post(f"/lessons/{lesson.id}/quiz", data={f"q{q.id}": q.correct}).data
    assert Progress.query.count() == 1 and UserAchievement.query.count() >= 1
    client.post(f"/lessons/{lesson.id}/quiz", data={f"q{q.id}": q.correct})
    assert Progress.query.count() == 1


def test_quiz_requires_login(client, seeded):
    lesson = Course.query.filter_by(slug="html-essentials").first().topics[0].lessons[0]
    assert client.post(f"/lessons/{lesson.id}/quiz", data={}).status_code == 302


def test_playground_is_sandboxed(client):
    html = client.get("/playground").data.decode()
    sandbox = re.search(r'<iframe[^>]*sandbox="([^"]*)"', html).group(1)
    assert "allow-scripts" in sandbox and "allow-same-origin" not in sandbox


def test_ticker_footer_and_filters(client, seeded):
    html = client.get("/").data.decode()
    assert "npm install express" in html and "ticker" in html and "Advanced Python" in html and "Create free account" in html
    filtered = client.get("/courses?lang=JavaScript").data.decode()
    assert filtered.count('class="lang-chip"') == 1 and "JavaScript Essentials" in filtered  # one card, not nine
    assert client.get("/courses").data.decode().count('class="lang-chip"') == 9


def test_admin_can_add_quiz_question(client, seeded):
    from app.models import User
    from app.models.user import ROLE_ADMIN
    a = User(username="root", email="root@x.com", role=ROLE_ADMIN); a.set_password("adminpass1")
    db.session.add(a); db.session.commit(); login(client, "root@x.com", "adminpass1")
    data = {"lesson_id": 1, "question": "2+2?", "option_a": "3", "option_b": "4", "option_c": "5", "option_d": "6", "correct": "b"}
    assert client.post("/admin/quiz-questions/new", data=data).status_code == 302
    assert QuizQuestion.query.filter_by(question="2+2?").first().correct == "b"
    assert client.post("/admin/quiz-questions/new", data={**data, "correct": "z"}).status_code == 400
