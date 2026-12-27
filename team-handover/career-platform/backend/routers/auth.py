"""注册 / 登录"""
from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from core.audit import log_action
from core.db import get_db
from core.security import create_access_token, hash_password, verify_password
from models import User
from schemas import LoginIn, RegisterIn, TokenOut, UserOut

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", response_model=TokenOut, status_code=201)
def register(payload: RegisterIn, db: Session = Depends(get_db)):
    exists = db.exec(select(User).where(User.email == payload.email)).first()
    if exists:
        raise HTTPException(status_code=400, detail="该邮箱已注册")

    user = User(
        email=payload.email,
        password_hash=hash_password(payload.password),
        role=payload.role,
        name=payload.name or payload.email.split("@")[0],
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    log_action(db, user.id, "register", f"user:{user.id}", {"role": user.role})
    return TokenOut(access_token=create_access_token(user.id), user=UserOut.model_validate(user))


@router.post("/login", response_model=TokenOut)
def login(payload: LoginIn, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    user = db.exec(select(User).where(User.email == email)).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="邮箱或密码错误")

    log_action(db, user.id, "login", f"user:{user.id}")
    return TokenOut(access_token=create_access_token(user.id), user=UserOut.model_validate(user))
