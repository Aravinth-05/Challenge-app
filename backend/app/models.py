from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(256))
    is_owner: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class Question(Base):
    """A daily yes/no poll question. ``good_answer`` records which answer
    direction is the "good" one (True = Yes is good, False = No is good).

    ``created_on`` / ``disabled_on`` track when the question was part of the
    daily poll, so historical streaks stay correct if questions change later.
    """

    __tablename__ = "questions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    text: Mapped[str] = mapped_column(String(255))
    good_answer: Mapped[bool] = mapped_column(Boolean)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_on: Mapped[date] = mapped_column(Date)
    disabled_on: Mapped[date | None] = mapped_column(Date, nullable=True)

    def active_on(self, d: date) -> bool:
        if d < self.created_on:
            return False
        if self.disabled_on is not None and d >= self.disabled_on:
            return False
        return True


class DailyAnswer(Base):
    """One user's yes/no answer to one question on one IST day."""

    __tablename__ = "daily_answers"
    __table_args__ = (
        UniqueConstraint("user_id", "question_id", "date", name="uq_user_question_date"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id"), index=True)
    answer: Mapped[bool] = mapped_column(Boolean)  # True = Yes
    date: Mapped[date] = mapped_column(Date, index=True)


class Settings(Base):
    """Singleton row (id=1): group-wide settings."""

    __tablename__ = "settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    member_cap: Mapped[int] = mapped_column(Integer, default=6)
