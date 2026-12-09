from app.extensions import db
from app.models.mixins import TimestampMixin

STATUSES = ("Accepted", "Wrong Answer", "Compilation Error", "Runtime Error",
            "Time Limit Exceeded", "Internal Execution Error")


class Submission(TimestampMixin, db.Model):
    __tablename__ = "submissions"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    challenge_id = db.Column(db.Integer, db.ForeignKey("challenges.id"), nullable=False)
    source_code = db.Column(db.Text, nullable=False)
    language = db.Column(db.String(20), default="cpp", nullable=False)
    status = db.Column(db.String(30), nullable=False)
    passed_tests = db.Column(db.Integer, default=0, nullable=False)
    total_tests = db.Column(db.Integer, default=0, nullable=False)
    time_ms = db.Column(db.Integer)
    memory_kb = db.Column(db.Integer)
    is_run_only = db.Column(db.Boolean, default=False, nullable=False)
    points_awarded = db.Column(db.Boolean, default=False, nullable=False)
    similarity_score = db.Column(db.Float)
    flagged_for_review = db.Column(db.Boolean, default=False, nullable=False)
    review_status = db.Column(db.String(20))  # pending / cleared / confirmed
    reviewed_by = db.Column(db.Integer, db.ForeignKey("users.id"))

    user = db.relationship("User", back_populates="submissions", foreign_keys=[user_id])
    challenge = db.relationship("Challenge", back_populates="submissions")
    __table_args__ = (
        db.Index("ix_sub_user_challenge", "user_id", "challenge_id"),
        db.Index("ix_sub_user_created", "user_id", "created_at"),
        db.Index("ix_sub_challenge_status", "challenge_id", "status"),
    )
