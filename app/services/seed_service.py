from app.extensions import db
from app.models import Course, Topic, Lesson
from seeds.cpp_course import COURSE, TOPICS


def seed_cpp_course():
    """Idempotent: returns False if the course already exists."""
    if Course.query.filter_by(slug=COURSE["slug"]).first():
        return False
    course = Course(**COURSE)
    for i, (title, desc, obj, content, code, out, mistakes) in enumerate(TOPICS, start=1):
        topic = Topic(title=title, description=desc, order_index=i)
        topic.lessons.append(Lesson(title=title, objectives=obj, content=content, example_code=code,
                                    expected_output=out, common_mistakes=mistakes))
        course.topics.append(topic)
    db.session.add(course)
    db.session.commit()
    return True


STARTER = "#include <iostream>\n#include <string>\nusing namespace std;\n\nint main() {\n    // Write your solution here\n    return 0;\n}\n"


def seed_challenges():
    """Idempotent. Returns the number of challenges created."""
    from app.models import Challenge, TestCase, Hint
    from seeds.cpp_challenges import CHALLENGES
    course = Course.query.filter_by(slug=COURSE["slug"]).first()
    if not course:
        return 0
    topics = {t.order_index: t for t in course.topics}
    created = 0
    for topic_no, title, diff, desc, cons, tests, hints in CHALLENGES:
        slug = title.lower().replace(" ", "-")
        if Challenge.query.filter_by(slug=slug).first():
            continue
        ch = Challenge(title=title, slug=slug, description=desc, constraints=cons, difficulty=diff,
                       points={"Easy": 10, "Medium": 20, "Hard": 30}[diff], starter_code=STARTER)
        for i, (inp, out, hidden) in enumerate(tests):
            ch.test_cases.append(TestCase(input_data=inp, expected_output=out, is_hidden=hidden, order_index=i))
        for lvl, text in enumerate(hints, start=1):
            ch.hints.append(Hint(level=lvl, content=text))
        topics[topic_no].challenges.append(ch)
        created += 1
    db.session.commit()
    return created


ACHIEVEMENTS = [
    ("first_solve", "First Solve", "Solve your first challenge.", "solved_count", 1),
    ("problem_solver", "Problem Solver", "Solve 5 challenges.", "solved_count", 5),
    ("coding_machine", "Coding Machine", "Solve 10 challenges.", "solved_count", 10),
    ("first_lesson", "First Lesson", "Complete your first lesson.", "lessons_completed", 1),
    ("bookworm", "Bookworm", "Complete 10 lessons.", "lessons_completed", 10),
    ("streak_3", "3-Day Streak", "Be active 3 days in a row.", "streak_days", 3),
    ("streak_7", "7-Day Streak", "Be active 7 days in a row.", "streak_days", 7),
    ("century", "Century", "Earn 100 points.", "points", 100),
]


def seed_achievements():
    from app.models import Achievement
    created = 0
    for code, name, desc, rule, value in ACHIEVEMENTS:
        if not Achievement.query.filter_by(code=code).first():
            db.session.add(Achievement(code=code, name=name, description=desc, rule_type=rule, rule_value=value))
            created += 1
    db.session.commit()
    return created


def seed_more_courses():
    """Adds the web and Python courses (with auto-checked quizzes). Idempotent; returns courses created."""
    from app.models import QuizQuestion
    from seeds.web_courses import COURSES
    created = 0
    for spec in COURSES:
        if Course.query.filter_by(slug=spec["slug"]).first():
            continue
        course = Course(title=spec["title"], slug=spec["slug"], language=spec["language"],
                        difficulty=spec["difficulty"], description=spec["description"], is_published=True)
        for i, (title, text, code, (q, opts, ok)) in enumerate(spec["topics"], start=1):
            lesson = Lesson(title=title, objectives=f"Understand: {title}", content=text, example_code=code)
            lesson.quiz.append(QuizQuestion(question=q, option_a=opts[0], option_b=opts[1], option_c=opts[2],
                                            option_d=opts[3], correct="abcd"[ok]))
            topic = Topic(title=title, description=text.split(". ")[0], order_index=i)
            topic.lessons.append(lesson)
            course.topics.append(topic)
        db.session.add(course)
        created += 1
    db.session.commit()
    return created
