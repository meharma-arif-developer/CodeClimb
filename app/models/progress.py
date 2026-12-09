from app.extensions import db
from app.models.mixins import TimestampMixin


class Progress(TimestampMixin, db.Model):
    __tablename__ = "progress"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    lesson_id = db.Column(db.Integer, db.ForeignKey("lessons.id", ondelete="CASCADE"), nullable=False)
    status = db.Column(db.String(20), default="completed", nullable=False)
    completed_at = db.Column(db.DateTime)
    user = db.relationship("User", back_populates="progress")
    lesson = db.relationship("Lesson", back_populates="progress")
    __table_args__ = (db.UniqueConstraint("user_id", "lesson_id", name="uq_progress_user_lesson"),)
