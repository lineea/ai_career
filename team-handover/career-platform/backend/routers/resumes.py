"""简历：保存 / 读取 / 更新（学生本人）"""
import json
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from core.audit import log_action
from core.db import get_db
from core.security import current_user
from models import Job, Resume, User, now_str
from schemas import ResumeIn, ResumeOut

router = APIRouter(prefix="/api/resumes", tags=["resumes"])


def _out(r: Resume) -> ResumeOut:
    return ResumeOut(
        id=r.id,
        job_id=r.job_id,
        template=r.template,
        content=json.loads(r.content or "{}"),
        page_count=r.page_count,
        updated_at=r.updated_at,
    )


@router.get("", response_model=List[ResumeOut])
def list_my_resumes(
    job_id: Optional[int] = None,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    conds = [Resume.student_id == user.id]
    if job_id is not None:
        conds.append(Resume.job_id == job_id)
    rows = db.exec(select(Resume).where(*conds).order_by(Resume.id.desc())).all()
    return [_out(r) for r in rows]


@router.post("", response_model=ResumeOut, status_code=201)
def create_resume(payload: ResumeIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if payload.job_id is not None and not db.get(Job, payload.job_id):
        raise HTTPException(status_code=404, detail="岗位不存在")
    r = Resume(
        student_id=user.id,
        job_id=payload.job_id,
        template=payload.template,
        content=json.dumps(payload.content, ensure_ascii=False),
        page_count=payload.page_count,
    )
    db.add(r)
    db.commit()
    db.refresh(r)
    log_action(db, user.id, "save_resume", f"resume:{r.id}", {"job_id": r.job_id, "page_count": r.page_count})
    return _out(r)


@router.get("/{resume_id}", response_model=ResumeOut)
def get_resume(resume_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    r = db.get(Resume, resume_id)
    if not r or r.student_id != user.id:
        raise HTTPException(status_code=404, detail="简历不存在")
    return _out(r)


@router.put("/{resume_id}", response_model=ResumeOut)
def update_resume(
    resume_id: int,
    payload: ResumeIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    r = db.get(Resume, resume_id)
    if not r or r.student_id != user.id:
        raise HTTPException(status_code=404, detail="简历不存在")
    if payload.job_id is not None and payload.job_id != r.job_id and not db.get(Job, payload.job_id):
        raise HTTPException(status_code=404, detail="岗位不存在")

    r.job_id = payload.job_id
    r.template = payload.template
    r.content = json.dumps(payload.content, ensure_ascii=False)
    r.page_count = payload.page_count
    r.updated_at = now_str()
    db.add(r)
    db.commit()
    db.refresh(r)
    log_action(db, user.id, "save_resume", f"resume:{r.id}", {"job_id": r.job_id, "page_count": r.page_count})
    return _out(r)
