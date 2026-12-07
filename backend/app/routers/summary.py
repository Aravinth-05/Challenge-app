from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..auth import get_current_user
from ..database import get_db
from ..models import DailyAnswer, Question, User
from ..streaks import compute_streaks
from ..tz import ist_today

router = APIRouter(prefix="/api/summary", tags=["summary"])


def build_answers_by_day(db: Session, user_id: int) -> dict:
    rows = db.query(DailyAnswer).filter(DailyAnswer.user_id == user_id).all()
    by_day = {}
    for r in rows:
        by_day.setdefault(r.date, {})[r.question_id] = r.answer
    return by_day


@router.get("")
def my_summary(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    # All questions ever (incl. inactive) so historical streaks stay correct
    questions = db.query(Question).all()
    by_day = build_answers_by_day(db, user.id)
    result = compute_streaks(by_day, questions, ist_today())

    q_lookup = {q.id: q for q in questions}
    return {
        "master_streak": result["master_streak"],
        "participation_streak": result["participation_streak"],
        "total_master_days": result["total_master_days"],
        "history": result["history"],
        "question_streaks": [
            {
                "question_id": qid,
                "text": q_lookup[qid].text,
                "good_answer": q_lookup[qid].good_answer,
                "streak": streak,
            }
            for qid, streak in result["question_streaks"].items()
            if q_lookup[qid].is_active  # history uses all questions; display only active ones
        ],
    }
