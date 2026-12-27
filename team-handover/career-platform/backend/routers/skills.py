"""技能字典与学生技能自评"""
import json
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, delete, select

from core.audit import log_action
from core.db import get_db
from core.security import current_user
from models import Skill, StudentSkill, User
from schemas import SkillOut, StudentSkillItem, StudentSkillOut

router = APIRouter(prefix="/api", tags=["skills"])


@router.get("/skills", response_model=List[SkillOut])
def list_skills(user: User = Depends(current_user), db: Session = Depends(get_db)):
    skills = db.exec(select(Skill).order_by(Skill.category, Skill.id)).all()
    return [
        SkillOut(id=s.id, name=s.name, category=s.category, aliases=json.loads(s.aliases or "[]"))
        for s in skills
    ]


@router.get("/me/skills", response_model=List[StudentSkillOut])
def my_skills(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.exec(
        select(StudentSkill, Skill)
        .join(Skill, StudentSkill.skill_id == Skill.id)
        .where(StudentSkill.student_id == user.id)
    ).all()
    return [
        StudentSkillOut(
            skill_id=s.id,
            skill_name=s.name,
            category=s.category,
            level=ss.level,
            evidence=ss.evidence,
        )
        for ss, s in rows
    ]


@router.put("/me/skills", response_model=List[StudentSkillOut])
def put_my_skills(
    items: List[StudentSkillItem],
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    if len(items) > 60:
        raise HTTPException(status_code=400, detail="技能条目过多")

    valid_ids = {s.id for s in db.exec(select(Skill)).all()}
    for it in items:
        if it.skill_id not in valid_ids:
            raise HTTPException(status_code=400, detail=f"技能不存在：{it.skill_id}")

    # 覆盖式保存：先清空再写入（同一事务）
    db.exec(delete(StudentSkill).where(StudentSkill.student_id == user.id))
    for it in items:
        db.add(StudentSkill(student_id=user.id, skill_id=it.skill_id, level=it.level, evidence=it.evidence))
    db.commit()

    log_action(db, user.id, "save_skills", f"user:{user.id}", {"count": len(items)})
    return my_skills(user=user, db=db)
