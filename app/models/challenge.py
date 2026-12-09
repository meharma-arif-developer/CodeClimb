from app.extensions import db
from app.models.mixins import TimestampMixin


class Challenge(TimestampMixin, db.Model):
    __tablename__ = "challenges"
    id = db.Column(db.Integer, primary_key=True)
    topic_id = db.Column(db.Integer, db.ForeignKey("topics.id", ondelete="CASCADE"), nullable=False, index=True)
    title = db.Column(db.String(150), nullable=False)
    slug = db.Column(db.String(160), unique=True, nullable=False, index=True)
    description = db.Column(db.Text, nullable=False)
    constraints = db.Column(db.Text, default="")
    difficulty = db.Column(db.String(10), default="Easy", nullable=False)
    points = db.Column(db.Integer, default=10, nullable=False)
    starter_code = db.Column(db.Text, default="")
    time_limit_s = db.Column(db.Float, default=2.0, nullable=False)
    memory_limit_kb = db.Column(db.Integer, default=128000, nullable=False)
    is_published = db.Column(db.Boolean, default=True, nullable=False)

    topic = db.relationship("Topic", back_populates="challenges")
    test_cases = db.relationship("TestCase", back_populates="challenge", cascade="all, delete-orphan",
                                 order_by="TestCase.order_index")
    hints = db.relationship("Hint", back_populates="challenge", cascade="all, delete-orphan",
                            order_by="Hint.level")
    # No cascade to submissions: history is preserved (unpublish instead of delete).
    submissions = db.relationship("Submission", back_populates="challenge")
    __table_args__ = (db.CheckConstraint("difficulty IN ('Easy','Medium','Hard')", name="ck_challenge_diff"),)

    @property
    def visible_test_cases(self):
        """The ONLY test cases that may ever be serialized to a browser."""
        return [t for t in self.test_cases if not t.is_hidden]


class TestCase(TimestampMixin, db.Model):
    __test__ = False  # stop pytest collecting this class
    __tablename__ = "test_cases"
    id = db.Column(db.Integer, primary_key=True)
    challenge_id = db.Column(db.Integer, db.ForeignKey("challenges.id", ondelete="CASCADE"), nullable=False, index=True)
    input_data = db.Column(db.Text, default="")
    expected_output = db.Column(db.Text, nullable=False)
    is_hidden = db.Column(db.Boolean, default=True, nullable=False)
    order_index = db.Column(db.Integer, default=0, nullable=False)
    challenge = db.relationship("Challenge", back_populates="test_cases")


class Hint(TimestampMixin, db.Model):
    __tablename__ = "hints"
    id = db.Column(db.Integer, primary_key=True)
    challenge_id = db.Column(db.Integer, db.ForeignKey("challenges.id", ondelete="CASCADE"), nullable=False, index=True)
    level = db.Column(db.Integer, nullable=False)  # 1 concept, 2 approach, 3 pseudocode
    content = db.Column(db.Text, nullable=False)
    challenge = db.relationship("Challenge", back_populates="hints")
    __table_args__ = (db.UniqueConstraint("challenge_id", "level", name="uq_hint_level"),
                      db.CheckConstraint("level BETWEEN 1 AND 3", name="ck_hint_level"))
