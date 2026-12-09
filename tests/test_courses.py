import pytest
from app.models import Course, Progress
from app.services.seed_service import seed_cpp_course
from tests.conftest import register, login


@pytest.fixture
def seeded(app):
    seed_cpp_course()


def test_seed_has_ten_topics_and_is_idempotent(seeded):
    assert seed_cpp_course() is False
    assert Course.query.count() == 1 and len(Course.query.first().topics) == 10


@pytest.mark.parametrize("path", ["/", "/about", "/features", "/privacy", "/terms", "/courses"])
def test_public_pages_ok(client, seeded, path):
    assert client.get(path).status_code == 200


def test_unknown_page_404_and_unpublished_hidden(client, seeded):
    assert client.get("/nonsense").status_code == 404
    from app.extensions import db
    c = Course.query.first(); c.is_published = False; db.session.commit()
    assert client.get(f"/courses/{c.slug}").status_code == 404
    assert client.get("/lessons/1").status_code == 404


def test_lesson_page_content(client, seeded):
    assert b"Hello, World!" in client.get("/lessons/1").data


def test_complete_requires_login(client, seeded):
    assert client.post("/lessons/1/complete").status_code == 302
    assert Progress.query.count() == 0


def test_complete_saves_once_and_shows_progress(client, seeded):
    register(client); login(client)
    client.post("/lessons/1/complete"); client.post("/lessons/1/complete")
    assert Progress.query.count() == 1
    assert b"1/10 lessons completed" in client.get("/courses").data
