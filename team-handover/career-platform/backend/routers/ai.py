"""AI 能力接口：JD 技能解析（教师）、简历要点生成（学生）"""
import json

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from ai.client import AIError
from ai.functions import parse_jd, write_resume
from core.audit import log_action
from core.db import get_db
from core.security import current_user, teacher_only
from models import Experience, Job, JobSkill, Skill, StudentSkill, User
from schemas import (
    ParseIn,
    ParseOut,
    ParseSkillOut,
    ResumeDraftExp,
    ResumeDraftIn,
    ResumeDraftOut,
    UnmatchedSkillOut,
)
from services.align import SkillAligner

router = APIRouter(prefix="/api/ai", tags=["ai"])


@router.post("/jd-parse", response_model=ParseOut)
def jd_parse(payload: ParseIn, user: User = Depends(teacher_only), db: Session = Depends(get_db)):
    """解析 JD 文本，返回对齐后的技能候选与未识别词（不直接写库，等教师确认后 PUT）"""
    job = db.get(Job, payload.job_id)
    if not job:
        raise HTTPException(status_code=404, detail="岗位不存在")

    try:
        result = parse_jd(job.jd_text)
    except AIError as e:
        raise HTTPException(status_code=502, detail=str(e))

    aligner = SkillAligner(db)
    merged = {}
    unmatched = []

    for kind, items in (("hard", result["hard_skills"]), ("soft", result["soft_skills"])):
        for it in items:
            skill, match = aligner.align(it["name"])
            if skill is None:
                unmatched.append(
                    UnmatchedSkillOut(
                        name=it["name"], weight=it["weight"], is_must=it["is_must"], evidence=it["evidence"]
                    )
                )
                continue
            cur = merged.get(skill.id)
            cand = {
                "skill_id": skill.id,
                "skill_name": skill.name,
                "category": skill.category,
                "weight": it["weight"],
                "is_must": bool(it["is_must"]) and kind == "hard",
                "evidence": it["evidence"],
                "match": match,
            }
            if cur is None or cand["weight"] > cur["weight"]:
                merged[skill.id] = cand

    skills = sorted(merged.values(), key=lambda x: x["weight"], reverse=True)
    log_action(db, user.id, "ai_parse_jd", f"job:{job.id}", {"matched": len(skills), "unmatched": len(unmatched)})

    return ParseOut(
        job_id=job.id,
        skills=[ParseSkillOut(**s) for s in skills],
        unmatched=unmatched,
        timing=result.get("timing"),
        education=result.get("education"),
    )


@router.post("/resume-draft", response_model=ResumeDraftOut)
def resume_draft(payload: ResumeDraftIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """根据学生档案 + 目标岗位生成简历要点（summary + 每段经历的 bullets）"""
    job = db.get(Job, payload.job_id)
    if not job:
        raise HTTPException(status_code=404, detail="岗位不存在")

    # 学生技能（按等级降序取前 8）
    skill_rows = db.exec(
        select(StudentSkill, Skill)
        .join(Skill, StudentSkill.skill_id == Skill.id)
        .where(StudentSkill.student_id == user.id)
    ).all()
    skill_rows.sort(key=lambda x: -x[0].level)

    # 学生经历
    exps = db.exec(
        select(Experience)
        .where(Experience.student_id == user.id)
        .order_by(Experience.sort_order, Experience.id)
    ).all()

    if not skill_rows and not exps:
        raise HTTPException(status_code=400, detail="请先在「我的档案」填写技能或项目经历")

    # 岗位技能要求
    job_skill_rows = db.exec(
        select(JobSkill, Skill)
        .join(Skill, JobSkill.skill_id == Skill.id)
        .where(JobSkill.job_id == job.id)
        .order_by(JobSkill.weight.desc())
    ).all()

    profile = {
        "name": user.name,
        "major": user.major,
        "grade": user.grade,
        "skills": [{"name": s.name, "level": ss.level} for ss, s in skill_rows[:8]],
    }
    job_info = {
        "title": job.title,
        "company": job.company,
        "skills": [{"name": s.name, "weight": js.weight} for js, s in job_skill_rows],
    }
    exp_list = [
        {
            "ref_id": str(e.id),
            "title": e.title,
            "role": e.role,
            "period": e.period,
            "bullets": json.loads(e.bullets or "[]"),
        }
        for e in exps
    ]

    try:
        draft = write_resume(profile, job_info, exp_list)
    except AIError as e:
        raise HTTPException(status_code=502, detail=str(e))

    log_action(db, user.id, "ai_resume_draft", f"job:{job.id}", {"experiences": len(exp_list)})
    return ResumeDraftOut(
        summary=draft["summary"],
        experiences=[ResumeDraftExp(**x) for x in draft["experiences"]],
    )
