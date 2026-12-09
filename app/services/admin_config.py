"""Describes every admin-editable table once; one generic CRUD engine uses it.
Field kinds: text, area (optional text), area! (required text), int, float, bool, select, fk."""
import re
from datetime import datetime
from app.extensions import db
from app.models import Course, Topic, Lesson, Challenge, TestCase, Hint, Achievement, Submission, Assessment, AssessmentQuestion, QuizQuestion

LEVELS = ["Beginner", "Intermediate", "Advanced"]
ENTITIES = {
    "courses": dict(model=Course, title="Courses", cols=["title", "language", "difficulty", "is_published"], fields=[
        ("title", "text"), ("slug", "text"), ("description", "area"), ("language", "text"),
        ("difficulty", "select", LEVELS), ("is_published", "bool")]),
    "topics": dict(model=Topic, title="Topics", cols=["course.title", "title", "order_index"], fields=[
        ("course_id", "fk", (Course, "title")), ("title", "text"), ("description", "area"), ("order_index", "int")]),
    "lessons": dict(model=Lesson, title="Lessons", cols=["topic.title", "title"], fields=[
        ("topic_id", "fk", (Topic, "title")), ("title", "text"), ("objectives", "area"), ("content", "area"),
        ("example_code", "area"), ("expected_output", "area"), ("common_mistakes", "area")]),
    "challenges": dict(model=Challenge, title="Challenges", cols=["title", "topic.title", "difficulty", "points", "is_published"], fields=[
        ("topic_id", "fk", (Topic, "title")), ("title", "text"), ("slug", "text"), ("description", "area!"),
        ("constraints", "area"), ("difficulty", "select", ["Easy", "Medium", "Hard"]), ("points", "int"),
        ("starter_code", "area"), ("time_limit_s", "float"), ("memory_limit_kb", "int"), ("is_published", "bool")]),
    "test-cases": dict(model=TestCase, title="Test Cases", cols=["challenge.title", "is_hidden", "order_index", "expected_output"], fields=[
        ("challenge_id", "fk", (Challenge, "title")), ("input_data", "area"), ("expected_output", "area!"),
        ("is_hidden", "bool"), ("order_index", "int")]),
    "hints": dict(model=Hint, title="Hints", cols=["challenge.title", "level", "content"], fields=[
        ("challenge_id", "fk", (Challenge, "title")), ("level", "select", [1, 2, 3]), ("content", "area!")]),
    "quiz-questions": dict(model=QuizQuestion, title="Quiz Questions", cols=["lesson.title", "question", "correct"], fields=[
        ("lesson_id", "fk", (Lesson, "title")), ("question", "area!"), ("option_a", "text"), ("option_b", "text"),
        ("option_c", "text"), ("option_d", "text"), ("correct", "select", ["a", "b", "c", "d"]), ("explanation", "area")]),
    "assessments": dict(model=Assessment, title="Assessments", cols=["title", "duration_min", "deadline", "randomize", "is_published"], fields=[
        ("title", "text"), ("duration_min", "int"), ("deadline", "datetime"), ("randomize", "bool"), ("is_published", "bool")]),
    "assessment-questions": dict(model=AssessmentQuestion, title="Assessment Questions", cols=["assessment.title", "challenge.title"], fields=[
        ("assessment_id", "fk", (Assessment, "title")), ("challenge_id", "fk", (Challenge, "title"))]),
    "achievements": dict(model=Achievement, title="Achievements", cols=["code", "name", "rule_type", "rule_value"], fields=[
        ("code", "text"), ("name", "text"), ("description", "area"),
        ("rule_type", "select", ["solved_count", "lessons_completed", "streak_days", "points"]), ("rule_value", "int")]),
}
RANGES = {"points": (1, 1000), "time_limit_s": (0.5, 10), "memory_limit_kb": (16000, 256000),
          "order_index": (0, 1000), "duration_min": (5, 300), "rule_value": (1, 100000)}
SLUG, CODE = re.compile(r"^[a-z0-9-]+$"), re.compile(r"^[a-z0-9_]+$")


def _get(obj, path):
    for part in path.split("."):
        obj = getattr(obj, part, None)
    return obj


def row_values(cfg, obj):
    out = []
    for c in cfg["cols"]:
        v = _get(obj, c)
        out.append("Yes" if v is True else "No" if v is False else ("" if v is None else str(v)[:60]))
    return out


def parse_form(cfg, form):
    """Server-side validation. Returns (clean_values, {field: message})."""
    values, errors = {}, {}
    for f in cfg["fields"]:
        name, kind = f[0], f[1]
        full = form.get(name) or ""
        raw = full.strip()
        try:
            if kind == "bool":
                values[name] = name in form
                continue
            if kind in ("text", "area!") and not raw:
                raise ValueError("This field is required.")
            if kind == "text":
                if len(raw) > 160: raise ValueError("Max 160 characters.")
                if name == "slug" and not SLUG.match(raw): raise ValueError("Use lowercase letters, numbers and hyphens.")
                if name == "code" and not CODE.match(raw): raise ValueError("Use lowercase letters, numbers and underscores.")
                values[name] = raw
            elif kind in ("area", "area!"):
                if len(full) > 20000: raise ValueError("Max 20,000 characters.")
                values[name] = full
            elif kind == "datetime":
                try:
                    values[name] = datetime.strptime(raw, "%Y-%m-%dT%H:%M") if raw else None
                except ValueError:
                    raise ValueError("Enter a valid date and time.")
            elif kind in ("int", "float", "fk"):
                num = float(raw) if kind == "float" else int(raw)
                lo, hi = RANGES.get(name, (None, None))
                if lo is not None and not lo <= num <= hi: raise ValueError(f"Must be between {lo} and {hi}.")
                if kind == "fk" and not db.session.get(f[2][0], num): raise ValueError("Choose a valid option.")
                values[name] = num
            elif kind == "select":
                match = [o for o in f[2] if str(o) == raw]
                if not match: raise ValueError("Choose a valid option.")
                values[name] = match[0]
        except ValueError as e:
            errors[name] = "Enter a valid number." if "invalid literal" in str(e) or "could not convert" in str(e) else str(e)
    return values, errors


def build_fields(cfg, form=None, obj=None, errors=None):
    fields = []
    for f in cfg["fields"]:
        name, kind = f[0], f[1]
        val = (name in form if kind == "bool" else form.get(name, "")) if form is not None else getattr(obj, name, "")
        if kind == "datetime" and hasattr(val, "strftime"):
            val = val.strftime("%Y-%m-%dT%H:%M")
        options = []
        if kind == "select":
            options = [(o, o) for o in f[2]]
        elif kind == "fk":
            options = [(o.id, getattr(o, f[2][1])) for o in f[2][0].query.order_by(f[2][0].id)]
        fields.append(dict(name=name, kind=kind, label=name.replace("_id", "").replace("_", " ").capitalize(),
                           value="" if val is None else val, options=options, error=(errors or {}).get(name)))
    return fields


def delete_blocker(entity, obj):
    """Content that students already submitted against is never hard-deleted (history is kept)."""
    ids = {"challenges": lambda: [obj.id], "topics": lambda: [c.id for c in obj.challenges],
           "courses": lambda: [c.id for t in obj.topics for c in t.challenges]}.get(entity, lambda: [])()
    if entity == "assessments" and obj.attempts:
        return "Cannot delete: students have attempted this assessment. Unpublish it instead."
    if ids and Submission.query.filter(Submission.challenge_id.in_(ids)).first():
        return "Cannot delete: students have submissions for this content. Unpublish it instead."
