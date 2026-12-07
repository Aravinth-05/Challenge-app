from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..auth import get_current_user
from ..database import get_db
from ..models import DailyAnswer, Question, User
from ..schemas import PollQuestionOut, SubmitIn, TodayOut
from ..tz import ist_today

router = APIRouter(prefix="/api/poll", tags=["poll"])


def _active_questions(db: Session):
    return db.query(Question).filter(Question.is_active.is_(True)).all()


@router.get("/today", response_model=TodayOut)
def today(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    d = ist_today()
    questions = _active_questions(db)
    rows = (
        db.query(DailyAnswer)
        .filter(DailyAnswer.user_id == user.id, DailyAnswer.date == d)
        .all()
    )
    answers = {r.question_id: r.answer for r in rows}
    return TodayOut(
        date=d,
        questions=[PollQuestionOut(id=q.id, text=q.text) for q in questions],
        answers=answers,
        submitted=bool(answers),
    )


@router.post("/submit")
def submit(body: SubmitIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    d = ist_today()
    active_ids = {q.id for q in _active_questions(db)}

    if not body.answers:
        raise HTTPException(400, "Nothing to submit — pick Yes or No for each question.")
    for a in body.answers:
        if a.question_id not in active_ids:
            raise HTTPException(400, "One of the questions is no longer active. Refresh and try again.")

    # Same-day resubmission replaces the previous answers (editable until IST midnight)
    db.query(DailyAnswer).filter(
        DailyAnswer.user_id == user.id, DailyAnswer.date == d
    ).delete()
    for a in body.answers:
        db.add(DailyAnswer(user_id=user.id, question_id=a.question_id, answer=a.answer, date=d))
    db.commit()
    return {"ok": True}
