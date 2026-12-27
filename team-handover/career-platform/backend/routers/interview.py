"""模拟面试：开始 / 逐轮问答 / 结束生成报告 / 读取报告"""
import json
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from ai.client import AIError
from ai.functions import interview_reply
from core.audit import log_action
from core.db import get_db
from core.security import current_user
from models import (
    Experience,
    Interview,
    InterviewReport,
    InterviewTurn,
    Job,
    JobSkill,
    Skill,
    StudentSkill,
    User,
    now_str,
)
from schemas import (
    InterviewFinishIn,
    InterviewReportOut,
    InterviewStartIn,
    InterviewStartOut,
    InterviewTurnIn,
    InterviewTurnOut,
    ReportDimensionOut,
)

router = APIRouter(prefix="/api/interview", tags=["interview"])

MAX_TURNS = 8  # 最多 8 个候选人回答（intro 1 + tech 4 + project 2 + behavior 1）


def _context(db: Session, user: User, job: Job) -> Dict[str, Any]:
    """组装候选人档案 + 目标岗位，喂给面试官"""
    skill_rows = db.exec(
        select(StudentSkill, Skill)
        .join(Skill, StudentSkill.skill_id == Skill.id)
        .where(StudentSkill.student_id == user.id)
    ).all()
    skill_rows.sort(key=lambda x: -x[0].level)
    exps = db.exec(select(Experience).where(Experience.student_id == user.id).order_by(Experience.id)).all()
    job_skills = db.exec(
        select(JobSkill, Skill)
        .join(Skill, JobSkill.skill_id == Skill.id)
        .where(JobSkill.job_id == job.id)
        .order_by(JobSkill.weight.desc())
    ).all()

    return {
        "profile": {
            "name": user.name,
            "major": user.major,
            "grade": user.grade,
            "skills": [{"name": s.name, "level": ss.level} for ss, s in skill_rows[:8]],
            "experiences": [
                {
                    "title": e.title,
                    "role": e.role,
                    "period": e.period,
                    "bullets": json.loads(e.bullets or "[]"),
                }
                for e in exps
            ],
        },
        "job": {
            "title": job.title,
            "company": job.company,
            "skills": [{"name": s.name, "weight": x.weight} for x, s in job_skills],
        },
    }


def _history(db: Session, interview_id: int) -> List[Dict[str, str]]:
    rows = db.exec(
        select(InterviewTurn).where(InterviewTurn.interview_id == interview_id).order_by(InterviewTurn.seq)
    ).all()
    return [{"role": t.role, "content": t.content} for t in rows]


def _next_seq(db: Session, interview_id: int) -> int:
    return len(db.exec(select(InterviewTurn).where(InterviewTurn.interview_id == interview_id)).all()) + 1


def _own_interview(interview_id: int, user: User, db: Session) -> Interview:
    itv = db.get(Interview, interview_id)
    if not itv or itv.student_id != user.id:
        raise HTTPException(status_code=404, detail="面试不存在")
    return itv


@router.post("/start", response_model=InterviewStartOut, status_code=201)
def start(payload: InterviewStartIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    job = db.get(Job, payload.job_id)
    if not job:
        raise HTTPException(status_code=404, detail="岗位不存在")

    ctx = _context(db, user, job)
    try:
        res = interview_reply(ctx["profile"], ctx["job"], [])
    except AIError as e:
        raise HTTPException(status_code=502, detail=str(e))

    itv = Interview(student_id=user.id, job_id=job.id, mode=payload.mode, status="ongoing")
    db.add(itv)
    db.commit()
    db.refresh(itv)

    db.add(
        InterviewTurn(
            interview_id=itv.id,
            seq=1,
            role="interviewer",
            content=res["reply"],
            eval=json.dumps(res["meta"].get("eval") or {}, ensure_ascii=False),
        )
    )
    db.commit()
    log_action(db, user.id, "interview_start", f"interview:{itv.id}", {"job_id": job.id})
    return InterviewStartOut(interview_id=itv.id, question=res["reply"], seq=1, stage=res["meta"].get("stage"))


@router.post("/turn", response_model=InterviewTurnOut)
def turn(payload: InterviewTurnIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    itv = _own_interview(payload.interview_id, user, db)
    if itv.status != "ongoing":
        raise HTTPException(status_code=400, detail="面试已结束")
    if not itv.job_id:
        raise HTTPException(status_code=400, detail="面试缺少关联岗位")

    answer = payload.answer.strip()
    seq = _next_seq(db, itv.id)
    db.add(InterviewTurn(interview_id=itv.id, seq=seq, role="candidate", content=answer))
    db.commit()

    # 达到轮数上限：直接结束，不再调模型
    answered = db.exec(
        select(InterviewTurn).where(
            InterviewTurn.interview_id == itv.id, InterviewTurn.role == "candidate"
        )
    ).all()
    if len(answered) >= MAX_TURNS:
        return InterviewTurnOut(interview_id=itv.id, question=None, seq=seq, stage="end", finished=True)

    job = db.get(Job, itv.job_id)
    if not job:
        raise HTTPException(status_code=404, detail="岗位不存在")
    ctx = _context(db, user, job)
    try:
        res = interview_reply(ctx["profile"], ctx["job"], _history(db, itv.id))
    except AIError as e:
        raise HTTPException(status_code=502, detail=str(e))

    db.add(
        InterviewTurn(
            interview_id=itv.id,
            seq=seq + 1,
            role="interviewer",
            content=res["reply"],
            eval=json.dumps(res["meta"].get("eval") or {}, ensure_ascii=False),
        )
    )
    db.commit()
    log_action(db, user.id, "interview_turn", f"interview:{itv.id}", {"seq": seq})

    return InterviewTurnOut(
        interview_id=itv.id,
        question=res["reply"],
        seq=seq + 1,
        stage=res["meta"].get("stage"),
        finished=res["meta"].get("stage") == "end",
    )


def _suggestions(dimensions: List[Dict[str, Any]]) -> List[str]:
    """按低分维度给建议（模板，稳定可解释）"""
    tips = {
        "专业深度": "针对目标岗位的核心技能补 1~2 个能讲透的项目细节（原理、取舍、踩过的坑）。",
        "表达结构": "回答用 STAR 结构组织：情境 → 任务 → 行动 → 结果，先给结论再展开。",
        "项目经验": "为每段经历补充量化结果（人数、耗时、提升比例、数据量），避免只说“负责”。",
        "沟通表达": "控制单次回答在一分钟内，先说结论，再补一到两个例子。",
        "学习潜力": "准备一个“最近自学了什么、怎么验证学会”的案例。",
    }
    out = []
    for d in sorted(dimensions, key=lambda x: x["score"]):
        if d["score"] < 3.5:
            out.append(f"{d['name']}偏弱（{d['score']} 分）：" + tips.get(d["name"], "建议加强该维度的针对性练习。"))
    if not out:
        out.append("整体表现不错，建议继续围绕目标岗位打磨 2~3 个深度项目案例，面试时主动展开。")
    return out[:4]


def _report_out(rep: InterviewReport, itv: Optional[Interview] = None) -> InterviewReportOut:
    scores = json.loads(rep.scores or "{}")
    evidence = json.loads(rep.evidence or "{}")
    suggestions = json.loads(rep.suggestions or "[]")
    dims = []
    for d in scores.get("dimensions") or []:
        dims.append(
            ReportDimensionOut(name=d["name"], score=d["score"], evidence=evidence.get(d["name"], []))
        )
    return InterviewReportOut(
        interview_id=rep.interview_id,
        overall=scores.get("overall", 0),
        dimensions=dims,
        suggestions=suggestions,
        finished_at=itv.ended_at if itv else None,
    )


@router.post("/finish", response_model=InterviewReportOut)
def finish(payload: InterviewFinishIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    itv = _own_interview(payload.interview_id, user, db)
    existing = db.get(InterviewReport, itv.id)
    if existing:
        return _report_out(existing, itv)

    turns = db.exec(
        select(InterviewTurn).where(
            InterviewTurn.interview_id == itv.id, InterviewTurn.role == "interviewer"
        )
    ).all()

    dims: Dict[str, Dict[str, Any]] = {}
    for t in turns:
        try:
            ev = json.loads(t.eval or "{}")
        except Exception:
            ev = {}
        if not isinstance(ev, dict) or not ev.get("dimension"):
            continue
        name = str(ev.get("dimension"))[:20]
        rec = dims.setdefault(name, {"scores": [], "evidence": []})
        try:
            rec["scores"].append(max(1.0, min(5.0, float(ev.get("score")))))
        except (TypeError, ValueError):
            pass
        if ev.get("evidence"):
            rec["evidence"].append(str(ev["evidence"])[:60])

    if not dims:
        dims = {"专业深度": {"scores": [3.0], "evidence": []}, "表达结构": {"scores": [3.0], "evidence": []}}

    dimensions = []
    for name, rec in dims.items():
        avg = round(sum(rec["scores"]) / len(rec["scores"]), 1) if rec["scores"] else 3.0
        dimensions.append({"name": name, "score": avg, "evidence": rec["evidence"][:3]})
    dimensions.sort(key=lambda x: -x["score"])

    overall = round(sum(d["score"] for d in dimensions) / len(dimensions), 1)
    suggestions = _suggestions(dimensions)

    rep = InterviewReport(
        interview_id=itv.id,
        scores=json.dumps(
            {"overall": overall, "dimensions": [{"name": d["name"], "score": d["score"]} for d in dimensions]},
            ensure_ascii=False,
        ),
        evidence=json.dumps({d["name"]: d["evidence"] for d in dimensions}, ensure_ascii=False),
        suggestions=json.dumps(suggestions, ensure_ascii=False),
    )
    db.add(rep)
    itv.status = "finished"
    itv.ended_at = now_str()
    db.add(itv)
    db.commit()
    db.refresh(rep)

    log_action(db, user.id, "interview_finish", f"interview:{itv.id}", {"overall": overall})
    return _report_out(rep, itv)


@router.get("/{interview_id}/report", response_model=InterviewReportOut)
def get_report(interview_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    itv = _own_interview(interview_id, user, db)
    rep = db.get(InterviewReport, interview_id)
    if not rep:
        raise HTTPException(status_code=404, detail="报告尚未生成，请先结束面试")
    return _report_out(rep, itv)
