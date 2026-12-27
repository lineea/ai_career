"""项目 / 实习经历 CRUD（学生本人）"""
import json
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from core.audit import log_action
from core.db import get_db
from core.security import current_user
from models import Experience, User
from schemas import ExperienceIn, ExperienceOut, ExperiencePatch

router = APIRouter(prefix="/api/experiences", tags=["experiences"])


def _out(e: Experience) -> ExperienceOut:
    return ExperienceOut(
        id=e.id,
        type=e.type,
        title=e.title,
        role=e.role,
        period=e.period,
        bullets=json.loads(e.bullets or "[]"),
        sort_order=e.sort_order,
    )


def _get_own(exp_id: int, user: User, db: Session) -> Experience:
    e = db.get(Experience, exp_id)
    if not e or e.student_id != user.id:
        raise HTTPException(status_code=404, detail="经历不存在")
    return e


@router.get("", response_model=List[ExperienceOut])
def list_experiences(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.exec(
        select(Experience)
        .where(Experience.student_id == user.id)
        .order_by(Experience.sort_order, Experience.id)
    ).all()
    return [_out(e) for e in rows]


@router.post("", response_model=ExperienceOut, status_code=201)
def create_experience(payload: ExperienceIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    e = Experience(
        student_id=user.id,
        type=payload.type,
        title=payload.title,
        role=payload.role,
        period=payload.period,
        bullets=json.dumps([b.strip() for b in payload.bullets if b.strip()], ensure_ascii=False),
        sort_order=payload.sort_order,
    )
    db.add(e)
    db.commit()
    db.refresh(e)
    log_action(db, user.id, "create_experience", f"experience:{e.id}", {"title": e.title})
    return _out(e)


@router.patch("/{exp_id}", response_model=ExperienceOut)
def update_experience(
    exp_id: int,
    payload: ExperiencePatch,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    e = _get_own(exp_id, user, db)
    data = payload.model_dump(exclude_unset=True)
    if "bullets" in data and data["bullets"] is not None:
        data["bullets"] = json.dumps([b.strip() for b in data["bullets"] if b.strip()], ensure_ascii=False)
    for key, value in data.items():
        setattr(e, key, value)
    db.add(e)
    db.commit()
    db.refresh(e)
    return _out(e)


@router.delete("/{exp_id}")
def delete_experience(exp_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    e = _get_own(exp_id, user, db)
    db.delete(e)
    db.commit()
    log_action(db, user.id, "delete_experience", f"experience:{exp_id}")
    return {"ok": True}
