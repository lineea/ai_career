"""当前用户档案"""
from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from core.audit import log_action
from core.db import get_db
from core.security import current_user
from models import Job, User
from schemas import UserOut, UserPatch

router = APIRouter(prefix="/api/me", tags=["me"])


@router.get("", response_model=UserOut)
def get_me(user: User = Depends(current_user)):
    return UserOut.model_validate(user)


@router.patch("", response_model=UserOut)
def patch_me(
    payload: UserPatch,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    data = payload.model_dump(exclude_unset=True)

    # 目标岗位必须是存在的岗位
    if "target_job_id" in data and data["target_job_id"] is not None:
        if not db.get(Job, data["target_job_id"]):
            raise HTTPException(status_code=404, detail="目标岗位不存在")

    for key, value in data.items():
        setattr(user, key, value)
    db.add(user)
    db.commit()
    db.refresh(user)

    log_action(db, user.id, "update_profile", f"user:{user.id}", data)
    return UserOut.model_validate(user)
