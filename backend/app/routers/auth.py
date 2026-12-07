from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..auth import create_token, get_current_user, hash_password, verify_password
from ..database import get_db
from ..models import Settings, User
from ..schemas import LoginIn, SignupIn, TokenOut, UserOut

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/signup", response_model=TokenOut)
def signup(body: SignupIn, db: Session = Depends(get_db)):
    settings = db.get(Settings, 1)
    member_count = db.query(func.count(User.id)).scalar()
    if settings is not None and member_count >= settings.member_cap:
        raise HTTPException(403, "The group is full — no new members can join.")

    name = body.name.strip()
    if not name:
        raise HTTPException(400, "Name cannot be empty")
    if db.query(User).filter(User.name == name).first():
        raise HTTPException(409, "That name is already taken — pick another one.")

    user = User(
        name=name,
        password_hash=hash_password(body.password),
        is_owner=(member_count == 0),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return TokenOut(token=create_token(user.id), user=UserOut.model_validate(user))


@router.post("/login", response_model=TokenOut)
def login(body: LoginIn, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.name == body.name.strip()).first()
    if user is None or not verify_password(body.password, user.password_hash):
        raise HTTPException(401, "Wrong name or password.")
    return TokenOut(token=create_token(user.id), user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user
