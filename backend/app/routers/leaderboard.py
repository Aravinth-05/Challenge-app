from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..auth import get_current_user
from ..database import get_db
from ..models import DailyAnswer, Question, User
from ..routers.summary import build_answers_by_day
from ..streaks import compute_streaks
from ..tz import ist_today

router = APIRouter(prefix="/api/leaderboard", tags=["leaderboard"])


@router.get("")
def leaderboard(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    questions = db.query(Question).all()
    active_questions = [q for q in questions if q.is_active]
    today = ist_today()

    rows = []
    for member in db.query(User).all():
        by_day = build_answers_by_day(db, member.id)
        result = compute_streaks(by_day, questions, today)
        rows.append(
            {
                "user_id": member.id,
                "name": member.name,
                "master_streak": result["master_streak"],
                "total_master_days": result["total_master_days"],
                "participation_streak": result["participation_streak"],
                "question_streaks": [
                    {
                        "question_id": q.id,
                        "text": q.text,
                        "streak": result["question_streaks"].get(q.id, 0),
                    }
                    for q in active_questions
                ],
                "is_me": member.id == user.id,
            }
        )

    rows.sort(key=lambda r: (-r["master_streak"], -r["total_master_days"], r["name"]))
    for i, r in enumerate(rows):
        r["rank"] = i + 1
    return rows
