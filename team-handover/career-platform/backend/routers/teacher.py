"""教师端：推荐列表、批量导出（鉴权下载）、审计日志 CSV"""
import csv
import io
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from sqlmodel import Session, func, select

from core.audit import log_action
from core.db import get_db
from core.security import teacher_only
from models import AuditLog, Job, StudentSkill, User
from schemas import ExportIn, ExportTaskOut, RecommendItem, RecommendOut
from services.export import MAX_STUDENTS, create_export, get_task
from services.match import compute_match

router = APIRouter(prefix="/api/teacher", tags=["teacher"])
audit_router = APIRouter(prefix="/api", tags=["audit"])


@router.get("/recommend/{job_id}", response_model=RecommendOut)
def recommend(job_id: int, user: User = Depends(teacher_only), db: Session = Depends(get_db)):
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="岗位不存在")

    students = db.exec(select(User).where(User.role == "student")).all()
    items = []
    for s in students:
        m = compute_match(db, s, job)
        cnt = db.exec(
            select(func.count()).select_from(StudentSkill).where(StudentSkill.student_id == s.id)
        ).one()
        items.append(
            RecommendItem(
                student_id=s.id,
                name=s.name or s.email,
                major=s.major,
                grade=s.grade,
                skill_count=int(cnt),
                **m,
            )
        )
    items.sort(key=lambda x: -x.score)

    log_action(db, user.id, "teacher_recommend", f"job:{job_id}", {"students": len(items)})
    return RecommendOut(job_id=job_id, items=items)


@router.post("/export", response_model=ExportTaskOut, status_code=201)
def export_resumes(payload: ExportIn, user: User = Depends(teacher_only), db: Session = Depends(get_db)):
    job = db.get(Job, payload.job_id)
    if not job:
        raise HTTPException(status_code=404, detail="岗位不存在")

    ids = list(dict.fromkeys(payload.student_ids))  # 去重保序
    if not ids:
        raise HTTPException(status_code=400, detail="请先选择要导出的学生")
    if len(ids) > MAX_STUDENTS:
        raise HTTPException(status_code=400, detail=f"一次最多导出 {MAX_STUDENTS} 人")

    task = create_export(payload.job_id, ids, user.id)
    log_action(db, user.id, "teacher_export", f"job:{job.id}", {"task_id": task["task_id"], "count": len(ids)})
    return ExportTaskOut(task_id=task["task_id"], status=task["status"], done=0, total=len(ids))


@router.get("/export/{task_id}", response_model=ExportTaskOut)
def export_status(task_id: str, user: User = Depends(teacher_only)):
    t = get_task(task_id)
    if not t or t.get("teacher_id") != user.id:
        raise HTTPException(status_code=404, detail="导出任务不存在或已过期")
    out = ExportTaskOut(
        task_id=t["task_id"],
        status=t["status"],
        done=t["done"],
        total=t["total"],
        message=t.get("message"),
    )
    if t["status"] == "done" and t.get("file"):
        out.download_url = f"/api/teacher/export/{task_id}/download"
    return out


@router.get("/export/{task_id}/download")
def export_download(task_id: str, user: User = Depends(teacher_only)):
    t = get_task(task_id)
    if not t or t.get("teacher_id") != user.id:
        raise HTTPException(status_code=404, detail="导出任务不存在或已过期")
    if t["status"] != "done" or not t.get("file"):
        raise HTTPException(status_code=400, detail="导出尚未完成")
    path = Path(t["file"])
    if not path.exists():
        raise HTTPException(status_code=404, detail="导出文件已过期，请重新导出")
    return FileResponse(str(path), media_type="application/zip", filename=f"resumes_{task_id}.zip")


@audit_router.get("/audit-logs")
def audit_logs(
    limit: int = 1000,
    user: User = Depends(teacher_only),
    db: Session = Depends(get_db),
):
    """导出使用记录 CSV（作业要求的“使用证据”来源）"""
    rows = db.exec(select(AuditLog).order_by(AuditLog.id.desc()).limit(min(limit, 5000))).all()
    users = {u.id: u for u in db.exec(select(User)).all()}

    buf = io.StringIO()
    buf.write("\ufeff")  # BOM：Excel 直接打开不乱码
    w = csv.writer(buf)
    w.writerow(["时间", "用户", "邮箱", "角色", "动作", "对象", "详情"])
    for r in rows:
        u = users.get(r.actor_id)
        w.writerow(
            [
                r.created_at,
                u.name if u else "",
                u.email if u else "",
                u.role if u else "",
                r.action,
                r.target or "",
                r.payload or "",
            ]
        )
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="audit_logs.csv"'},
    )
