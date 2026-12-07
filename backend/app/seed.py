from sqlalchemy.orm import Session

from .models import Question, Settings
from .tz import ist_today

DEFAULT_QUESTIONS = [
    ("Did I smoke?", False),        # good answer: No
    ("Did I go to gym?", True),     # good answer: Yes
    ("Did I track calories?", True)  # good answer: Yes
]

DEFAULT_MEMBER_CAP = 6


def seed(db: Session) -> None:
    """Create default settings and the starting poll on first run."""
    if db.get(Settings, 1) is None:
        db.add(Settings(id=1, member_cap=DEFAULT_MEMBER_CAP))

    if db.query(Question).count() == 0:
        today = ist_today()
        for text, good in DEFAULT_QUESTIONS:
            db.add(
                Question(
                    text=text,
                    good_answer=good,
                    is_active=True,
                    created_on=today,
                    disabled_on=None,
                )
            )
    db.commit()
