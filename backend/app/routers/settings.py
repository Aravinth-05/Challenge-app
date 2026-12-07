from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..auth import require_owner
from ..database import get_db
from ..models import Settings, User
from ..schemas import SettingsOut, SettingsUpdate

router = APIRouter(prefix="/api/settings", tags=["settings"])


def _current(db: Session) -> SettingsOut:
    settings = db.get(Settings, 1)
    count = db.query(func.count(User.id)).scalar()
    return SettingsOut(member_count=count, member_cap=settings.member_cap if settings else 6)


@router.get("", response_model=SettingsOut)
def get_settings(db: Session = Depends(get_db)):
    # Public on purpose: the signup page needs to show "group is full".
    return _current(db)


@router.patch("", response_model=SettingsOut)
def update_settings(body: SettingsUpdate, owner: User = Depends(require_owner), db: Session = Depends(get_db)):
    settings = db.get(Settings, 1)
    if settings is None:
        settings = Settings(id=1, member_cap=body.member_cap)
        db.add(settings)
    else:
        count = db.query(func.count(User.id)).scalar()
        if body.member_cap < count:
            raise HTTPException(400, f"Cap cannot be below the current member count ({count}).")
        settings.member_cap = body.member_cap
    db.commit()
    return _current(db)
