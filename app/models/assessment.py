from app.extensions import db
from app.models.mixins import TimestampMixin, utcnow


class Assessment(TimestampMixin, db.Model):
    __tablename__ = "assessments"
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    duration_min = db.Column(db.Integer, default=30, nullable=False)
    deadline = db.Column(db.DateTime)  # naive UTC; nobody can start after this
    randomize = db.Column(db.Boolean, default=True, nullable=False)
    is_published = db.Column(db.Boolean, default=False, nullable=False)
    questions = db.relationship("AssessmentQuestion", back_populates="assessment", cascade="all, delete-orphan")
    attempts = db.relationship("AssessmentAttempt", back_populates="assessment", cascade="all, delete-orphan")


class AssessmentQuestion(db.Model):
    __tablename__ = "assessment_questions"
    id = db.Column(db.Integer, primary_key=True)
    assessment_id = db.Column(db.Integer, db.ForeignKey("assessments.id", ondelete="CASCADE"), nullable=False, index=True)
    challenge_id = db.Column(db.Integer, db.ForeignKey("challenges.id"), nullable=False)
    assessment = db.relationship("Assessment", back_populates="questions")
    challenge = db.relationship("Challenge")
    __table_args__ = (db.UniqueConstraint("assessment_id", "challenge_id", name="uq_assessment_question"),)


class AssessmentAttempt(db.Model):
    __tablename__ = "assessment_attempts"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    assessment_id = db.Column(db.Integer, db.ForeignKey("assessments.id", ondelete="CASCADE"), nullable=False)
    started_at = db.Column(db.DateTime, default=lambda: utcnow().replace(tzinfo=None), nullable=False)
    submitted_at = db.Column(db.DateTime)
    score = db.Column(db.Integer)
    total = db.Column(db.Integer)
    assessment = db.relationship("Assessment", back_populates="attempts")
    __table_args__ = (db.UniqueConstraint("user_id", "assessment_id", name="uq_attempt_user_assessment"),)
