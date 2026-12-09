from flask import Blueprint, render_template, abort
from app.models import Course, Lesson, Challenge

bp = Blueprint("main", __name__)

FEATURES = [
    ("Structured lessons", "Short explanations, example code and common mistakes for every topic."),
    ("Real coding practice", "Write C++ in a Monaco editor, run sample tests and submit your solution."),
    ("Automatic evaluation", "Submissions run on Judge0 against hidden tests and return a clear verdict."),
    ("Guided hints", "Three levels: concept, approach and pseudocode. Never the full answer at once."),
    ("Progress and achievements", "Points, daily streaks, badges and an activity chart built from your real work."),
    ("Personalised revision", "Weak topics are found from your attempts; lessons and easier tasks are suggested."),
    ("Live code playground", "Write HTML, CSS and JavaScript and see the result instantly, in a safe sandbox."),
    ("Instant quizzes", "Lessons end with a quiz that is checked automatically, and passing completes the lesson."),
]
PAGES = {
    "about": ("About CodeClimb", [
        "Mission: help beginners learn programming by doing, with clear lessons and real practice.",
        "Vision: a place where every student can measure their own progress honestly.",
        "Problem: beginners often read theory but never practise, or practise without feedback. CodeClimb joins structured lessons, quizzes, a live playground and automatic code evaluation."]),
    "privacy": ("Privacy Policy", [
        "CodeClimb stores your username, email, hashed password, learning progress and submitted code to provide the service.",
        "Passwords are never stored in plain text. Your data is not sold or shared. Leaderboard visibility is off unless you enable it."]),
    "terms": ("Terms and Conditions", [
        "CodeClimb is an educational project provided as is. Use it honestly: do not attempt to disrupt the service or access other users' data.",
        "Accounts may be disabled for misuse."]),
}


@bp.route("/")
def home():
    courses = Course.query.filter_by(is_published=True).order_by(Course.id).limit(6).all()
    counts = [("Courses", Course.query.filter_by(is_published=True).count()), ("Lessons", Lesson.query.count()),
              ("Coding challenges", Challenge.query.filter_by(is_published=True).count())]
    return render_template("public/home.html", courses=courses, stats=[(l, n) for l, n in counts if n], features=FEATURES)


@bp.route("/features")
def features():
    return render_template("public/features.html", features=FEATURES)


@bp.route("/playground")
def playground():
    return render_template("public/playground.html")


@bp.route("/<page>")
def static_page(page):
    if page not in PAGES:
        abort(404)
    title, paragraphs = PAGES[page]
    return render_template("public/page.html", title=title, paragraphs=paragraphs)
