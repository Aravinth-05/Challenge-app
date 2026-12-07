from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..auth import require_owner
from ..database import get_db
from ..models import DailyAnswer, User
from ..schemas import MemberOut

router = APIRouter(prefix="/api/members", tags=["members"])


@router.get("", response_model=list[MemberOut])
def list_members(owner: User = Depends(require_owner), db: Session = Depends(get_db)):
    return db.query(User).order_by(User.id).all()


@router.delete("/{user_id}")
def remove_member(user_id: int, owner: User = Depends(require_owner), db: Session = Depends(get_db)):
    target = db.get(User, user_id)
    if target is None:
        raise HTTPException(404, "Member not found")
    if target.id == owner.id or target.is_owner:
        raise HTTPException(400, "The owner account cannot be removed.")

    # Remove their answers too, so no orphaned history is left behind.
    db.query(DailyAnswer).filter(DailyAnswer.user_id == target.id).delete()
    db.delete(target)
    db.commit()
    return {"ok": True, "removed": target.name}
