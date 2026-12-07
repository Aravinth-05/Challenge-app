from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field


# ---- auth ----

class SignupIn(BaseModel):
    name: str = Field(min_length=2, max_length=32)
    password: str = Field(min_length=4, max_length=128)


class LoginIn(BaseModel):
    name: str = Field(min_length=2, max_length=32)
    password: str = Field(min_length=1, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    is_owner: bool


class TokenOut(BaseModel):
    token: str
    user: UserOut


class MemberOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    is_owner: bool
    created_at: datetime


# ---- questions ----

class QuestionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    text: str
    good_answer: bool
    is_active: bool


class QuestionCreate(BaseModel):
    text: str = Field(min_length=3, max_length=200)
    good_answer: bool  # True = "Yes" is the good answer


class QuestionUpdate(BaseModel):
    text: str | None = Field(default=None, min_length=3, max_length=200)
    good_answer: bool | None = None
    is_active: bool | None = None


# ---- poll ----

class AnswerIn(BaseModel):
    question_id: int
    answer: bool  # True = Yes


class SubmitIn(BaseModel):
    answers: list[AnswerIn]


class PollQuestionOut(BaseModel):
    id: int
    text: str


class TodayOut(BaseModel):
    date: date
    questions: list[PollQuestionOut]
    answers: dict[int, bool]  # question_id -> bool (empty if not submitted yet)
    submitted: bool


# ---- settings ----

class SettingsOut(BaseModel):
    member_count: int
    member_cap: int


class SettingsUpdate(BaseModel):
    member_cap: int = Field(ge=2, le=50)
