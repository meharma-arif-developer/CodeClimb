from app.extensions import db
from app.models.mixins import TimestampMixin, utcnow


class Achievement(TimestampMixin, db.Model):
    __tablename__ = "achievements"
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(50), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, default="")
    rule_type = db.Column(db.String(30), nullable=False)  # e.g. solved_count, streak_days, points
    rule_value = db.Column(db.Integer, nullable=False)
    awards = db.relationship("UserAchievement", back_populates="achievement", cascade="all, delete-orphan")


class UserAchievement(db.Model):
    __tablename__ = "user_achievements"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    achievement_id = db.Column(db.Integer, db.ForeignKey("achievements.id", ondelete="CASCADE"), nullable=False)
    earned_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    user = db.relationship("User", back_populates="achievements")
    achievement = db.relationship("Achievement", back_populates="awards")
    __table_args__ = (db.UniqueConstraint("user_id", "achievement_id", name="uq_user_achievement"),)
