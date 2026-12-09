from app.extensions import db
from app.models.mixins import TimestampMixin


class Course(TimestampMixin, db.Model):
    __tablename__ = "courses"
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    slug = db.Column(db.String(160), unique=True, nullable=False, index=True)
    description = db.Column(db.Text, default="")
    language = db.Column(db.String(30), nullable=False)
    difficulty = db.Column(db.String(20), default="Beginner", nullable=False)
    is_published = db.Column(db.Boolean, default=False, nullable=False)
    topics = db.relationship("Topic", back_populates="course", cascade="all, delete-orphan",
                             order_by="Topic.order_index")


class Topic(TimestampMixin, db.Model):
    __tablename__ = "topics"
    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey("courses.id", ondelete="CASCADE"), nullable=False, index=True)
    title = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, default="")
    order_index = db.Column(db.Integer, default=0, nullable=False)
    course = db.relationship("Course", back_populates="topics")
    lessons = db.relationship("Lesson", back_populates="topic", cascade="all, delete-orphan")
    challenges = db.relationship("Challenge", back_populates="topic", cascade="all, delete-orphan")
    __table_args__ = (db.UniqueConstraint("course_id", "order_index", name="uq_topic_order"),)


class Lesson(TimestampMixin, db.Model):
    __tablename__ = "lessons"
    id = db.Column(db.Integer, primary_key=True)
    topic_id = db.Column(db.Integer, db.ForeignKey("topics.id", ondelete="CASCADE"), nullable=False, index=True)
    title = db.Column(db.String(150), nullable=False)
    objectives = db.Column(db.Text, default="")
    content = db.Column(db.Text, default="")
    example_code = db.Column(db.Text, default="")
    expected_output = db.Column(db.Text, default="")
    common_mistakes = db.Column(db.Text, default="")
    topic = db.relationship("Topic", back_populates="lessons")
    progress = db.relationship("Progress", back_populates="lesson", cascade="all, delete-orphan")
