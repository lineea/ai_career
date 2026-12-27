"""岗位：列表 / 详情 / 新建 / 编辑（教师）"""
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_
from sqlmodel import Session, delete, func, select

from core.audit import log_action
from core.db import get_db
from core.security import current_user, teacher_only
from models import Job, JobSkill, Skill, User
from schemas import JobDetail, JobIn, JobListOut, JobOut, JobPatch, JobSkillIn, JobSkillOut

router = APIRouter(prefix="/api/jobs", tags=["jobs"])


def _skill_rows(db: Session, job_id: int) -> List[JobSkillOut]:
    rows = db.exec(
        select(JobSkill, Skill)
        .join(Skill, JobSkill.skill_id == Skill.id)
        .where(JobSkill.job_id == job_id)
        .order_by(JobSkill.weight.desc())
    ).all()
    return [
        JobSkillOut(
            skill_id=s.id,
            skill_name=s.name,
            category=s.category,
            weight=js.weight,
            is_must=bool(js.is_must),
            evidence=js.evidence,
        )
        for js, s in rows
    ]


@router.get("", response_model=JobListOut)
def list_jobs(
    q: Optional[str] = Query(default=None, description="搜索标题 / 公司 / JD 正文"),
    city: Optional[str] = None,
    status: Optional[str] = Query(default=None, description="open / closed / all"),
    page: int = Query(default=1, ge=1),
    size: int = Query(default=10, ge=1, le=50),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    conds = []
    # 非教师（学生 / 校友）只能看到已上架岗位；教师可看全部
    if user.role != "teacher":
        conds.append(Job.status == "open")
    elif status in ("open", "closed"):
        conds.append(Job.status == status)

    if city:
        conds.append(Job.city == city)
    if q:
        kw = f"%{q.strip()}%"
        conds.append(or_(Job.title.like(kw), Job.company.like(kw), Job.jd_text.like(kw)))

    total = db.exec(select(func.count()).select_from(Job).where(*conds)).one()
    items = db.exec(
        select(Job).where(*conds).order_by(Job.id.desc()).offset((page - 1) * size).limit(size)
    ).all()

    return JobListOut(
        items=[JobOut.model_validate(j) for j in items],
        total=total,
        page=page,
        size=size,
    )


@router.get("/{job_id}", response_model=JobDetail)
def get_job(job_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="岗位不存在")
    if job.status != "open" and user.role != "teacher":
        raise HTTPException(status_code=404, detail="岗位不存在或已下架")

    detail = JobDetail.model_validate(job)
    detail.skills = _skill_rows(db, job_id)
    return detail


@router.post("", response_model=JobDetail, status_code=201)
def create_job(payload: JobIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """教师、在校生、校友均可录入岗位需求；技能要求由教师在岗位管理里解析补充"""
    job = Job(**payload.model_dump(), created_by=user.id)
    db.add(job)
    db.commit()
    db.refresh(job)

    log_action(db, user.id, "create_job", f"job:{job.id}", {"title": job.title, "by_role": user.role})
    detail = JobDetail.model_validate(job)
    detail.skills = []
    return detail


@router.patch("/{job_id}", response_model=JobDetail)
def update_job(
    job_id: int,
    payload: JobPatch,
    user: User = Depends(teacher_only),
    db: Session = Depends(get_db),
):
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="岗位不存在")

    data = payload.model_dump(exclude_unset=True)
    for key, value in data.items():
        setattr(job, key, value)
    db.add(job)
    db.commit()
    db.refresh(job)

    log_action(db, user.id, "update_job", f"job:{job.id}", data)
    detail = JobDetail.model_validate(job)
    detail.skills = _skill_rows(db, job_id)
    return detail


@router.put("/{job_id}/skills", response_model=JobDetail)
def put_job_skills(
    job_id: int,
    items: List[JobSkillIn],
    user: User = Depends(teacher_only),
    db: Session = Depends(get_db),
):
    """人工校正后的技能列表落库（覆盖式保存）"""
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="岗位不存在")

    valid_ids = {s.id for s in db.exec(select(Skill)).all()}
    seen = set()
    for it in items:
        if it.skill_id not in valid_ids:
            raise HTTPException(status_code=400, detail=f"技能不存在：{it.skill_id}")
        if it.skill_id in seen:
            raise HTTPException(status_code=400, detail=f"技能重复：{it.skill_id}")
        seen.add(it.skill_id)

    db.exec(delete(JobSkill).where(JobSkill.job_id == job_id))
    for it in items:
        db.add(
            JobSkill(
                job_id=job_id,
                skill_id=it.skill_id,
                weight=round(max(0.0, min(1.0, it.weight)), 2),
                is_must=1 if it.is_must else 0,
                evidence=(it.evidence or None),
            )
        )
    db.commit()

    log_action(db, user.id, "save_job_skills", f"job:{job_id}", {"count": len(items)})
    detail = JobDetail.model_validate(job)
    detail.skills = _skill_rows(db, job_id)
    return detail
