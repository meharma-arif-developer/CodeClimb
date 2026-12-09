from sqlalchemy.orm import backref
from app.extensions import db
from app.models.mixins import TimestampMixin, utcnow


class Enrollment(db.Model):
    """A student's own choice to follow a course."""
    __tablename__ = "enrollments"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    course_id = db.Column(db.Integer, db.ForeignKey("courses.id", ondelete="CASCADE"), nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    user = db.relationship("User", backref=backref("enrollments", cascade="all, delete-orphan"))
    course = db.relationship("Course", backref=backref("enrollments", cascade="all, delete-orphan"))
    __table_args__ = (db.UniqueConstraint("user_id", "course_id", name="uq_enrollment"),)


class QuizQuestion(TimestampMixin, db.Model):
    """Multiple-choice question checked automatically by the server."""
    __tablename__ = "quiz_questions"
    id = db.Column(db.Integer, primary_key=True)
    lesson_id = db.Column(db.Integer, db.ForeignKey("lessons.id", ondelete="CASCADE"), nullable=False, index=True)
    question = db.Column(db.Text, nullable=False)
    option_a = db.Column(db.String(300), nullable=False)
    option_b = db.Column(db.String(300), nullable=False)
    option_c = db.Column(db.String(300), nullable=False)
    option_d = db.Column(db.String(300), nullable=False)
    correct = db.Column(db.String(1), nullable=False)  # a, b, c or d
    explanation = db.Column(db.Text, default="")
    lesson = db.relationship("Lesson", backref=backref("quiz", cascade="all, delete-orphan", order_by="QuizQuestion.id"))
    __table_args__ = (db.CheckConstraint("correct IN ('a','b','c','d')", name="ck_quiz_correct"),)

    @property
    def options(self):
        return [("a", self.option_a), ("b", self.option_b), ("c", self.option_c), ("d", self.option_d)]
