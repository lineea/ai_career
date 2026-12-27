"""人岗匹配：规则算分 + 差距清单（纯计算，不调模型）

score = 0.60 * 技能覆盖 + 0.25 * 熟练度匹配 + 0.15 * 条件符合度（0~100）
"""
import re
from datetime import date
from typing import Any, Dict, List, Optional, Tuple

from sqlmodel import Session, func, select

from models import Job, JobSkill, Skill, StudentSkill, User


def _months(duration: Optional[str]) -> Optional[int]:
    if not duration:
        return None
    m = re.search(r"(\d+)", duration)
    return int(m.group(1)) if m else None


def time_fit(grade: Optional[int], job: Job) -> Tuple[float, str]:
    """时间要求与年级的匹配度（0~1）+ 文字说明"""
    dur_txt = job.duration or "时长未注明"
    if job.deadline:
        try:
            if date.fromisoformat(job.deadline[:10]) < date.today():
                return 0.0, f"招聘已于 {job.deadline} 截止"
        except ValueError:
            pass
    if grade == 4:
        return 1.0, f"你为大四，可全职实习；岗位要求 {dur_txt}"
    if grade == 3:
        months = _months(job.duration)
        if months is not None and months <= 3:
            return 0.8, f"你为大三，暑期可完成 {dur_txt}"
        return 0.5, f"你为大三，仅暑期可实习；岗位要求 {dur_txt}"
    if grade in (1, 2):
        return 0.5, f"你为大一/大二，时间较灵活但经验有限；岗位要求 {dur_txt}"
    return 0.8, f"未填写年级，按中性计；岗位要求 {dur_txt}"


def compute_match(db: Session, student: User, job: Job) -> Dict[str, Any]:
    job_rows = db.exec(
        select(JobSkill, Skill)
        .join(Skill, JobSkill.skill_id == Skill.id)
        .where(JobSkill.job_id == job.id)
        .order_by(JobSkill.weight.desc())
    ).all()
    my_rows = db.exec(
        select(StudentSkill).where(StudentSkill.student_id == student.id)
    ).all()
    my = {ss.skill_id: ss for ss in my_rows}

    # 每个技能被多少个岗位要求（用于差距清单里的“市场热度”）
    cnt_rows = db.exec(
        select(JobSkill.skill_id, func.count()).group_by(JobSkill.skill_id)
    ).all()
    job_count = {sid: c for sid, c in cnt_rows}

    total_w = sum(js.weight for js, _ in job_rows)
    hit_w = 0.0
    prof_num = 0.0
    prof_den = 0.0
    hit = 0
    gaps: List[Dict[str, Any]] = []

    for js, s in job_rows:
        if js.skill_id in my:
            hit += 1
            hit_w += js.weight
            lv = my[js.skill_id].level
            factor = 1.0 if lv >= 4 else (0.6 if lv == 3 else 0.3)
            prof_num += js.weight * factor
            prof_den += js.weight
        else:
            gaps.append(
                {
                    "skill_id": s.id,
                    "skill_name": s.name,
                    "weight": round(js.weight, 2),
                    "is_must": bool(js.is_must),
                    "job_count": int(job_count.get(s.id, 0)),
                }
            )

    coverage = hit_w / total_w if total_w > 0 else 0.0
    proficiency = prof_num / prof_den if prof_den > 0 else 0.0
    condition, time_note = time_fit(student.grade, job)

    score = round(100 * (0.60 * coverage + 0.25 * proficiency + 0.15 * condition), 1)

    return {
        "job_id": job.id,
        "score": score,
        "breakdown": {
            "coverage": round(coverage, 3),
            "proficiency": round(proficiency, 3),
            "condition": round(condition, 3),
        },
        "hit": hit,
        "total": len(job_rows),
        "gaps": gaps,
        "time_note": time_note,
    }
