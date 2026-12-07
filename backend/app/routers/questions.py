from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..auth import get_current_user, require_owner
from ..database import get_db
from ..models import Question, User
from ..schemas import QuestionCreate, QuestionOut, QuestionUpdate
from ..tz import ist_today

router = APIRouter(prefix="/api/questions", tags=["questions"])


@router.get("", response_model=list[QuestionOut])
def list_active(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(Question).filter(Question.is_active.is_(True)).all()


@router.get("/all", response_model=list[QuestionOut])
def list_all(owner: User = Depends(require_owner), db: Session = Depends(get_db)):
    """Every question ever, for the owner's management page."""
    return db.query(Question).order_by(Question.id).all()


@router.post("", response_model=QuestionOut)
def create_question(body: QuestionCreate, owner: User = Depends(require_owner), db: Session = Depends(get_db)):
    q = Question(
        text=body.text.strip(),
        good_answer=body.good_answer,
        is_active=True,
        created_on=ist_today(),
        disabled_on=None,
    )
    db.add(q)
    db.commit()
    db.refresh(q)
    return q


@router.patch("/{question_id}", response_model=QuestionOut)
def update_question(
    question_id: int,
    body: QuestionUpdate,
    owner: User = Depends(require_owner),
    db: Session = Depends(get_db),
):
    q = db.get(Question, question_id)
    if q is None:
        raise HTTPException(404, "Question not found")

    if body.text is not None:
        q.text = body.text.strip()
    if body.good_answer is not None:
        q.good_answer = body.good_answer
    if body.is_active is not None:
        if body.is_active and not q.is_active:
            q.is_active = True
            q.disabled_on = None
        elif not body.is_active and q.is_active:
            q.is_active = False
            q.disabled_on = ist_today()

    db.commit()
    db.refresh(q)
    return q
