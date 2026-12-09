from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app.extensions import db, login_manager
from app.models.mixins import TimestampMixin

ROLE_STUDENT, ROLE_ADMIN = "student", "admin"


class User(UserMixin, TimestampMixin, db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(30), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(10), default=ROLE_STUDENT, nullable=False)
    total_points = db.Column(db.Integer, default=0, nullable=False)
    current_streak = db.Column(db.Integer, default=0, nullable=False)
    longest_streak = db.Column(db.Integer, default=0, nullable=False)
    last_active_date = db.Column(db.Date)
    show_on_leaderboard = db.Column(db.Boolean, default=False, nullable=False)
    paste_restriction = db.Column(db.Boolean, default=False, nullable=False)
    is_active_account = db.Column(db.Boolean, default=True, nullable=False)

    submissions = db.relationship("Submission", back_populates="user",
                                  foreign_keys="Submission.user_id", cascade="all, delete-orphan")
    progress = db.relationship("Progress", back_populates="user", cascade="all, delete-orphan")
    achievements = db.relationship("UserAchievement", back_populates="user", cascade="all, delete-orphan")

    __table_args__ = (db.CheckConstraint("role IN ('student','admin')", name="ck_user_role"),)

    def set_password(self, raw):
        self.password_hash = generate_password_hash(raw)

    def check_password(self, raw):
        return check_password_hash(self.password_hash, raw)

    @property
    def is_admin(self):
        return self.role == ROLE_ADMIN

    @property
    def is_active(self):  # Flask-Login hook: disabled accounts cannot log in
        return self.is_active_account


@login_manager.user_loader
def load_user(user_id):
    u = db.session.get(User, int(user_id))
    return u if u and u.is_active else None  # disabled accounts are logged out immediately
