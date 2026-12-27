"""批量导出：串行渲染 PDF → 打包 ZIP（内存任务表 + 后台线程，不引入队列）

2G 内存下必须串行：WeasyPrint 单份峰值约 150 MB。
"""
import gc
import json
import os
import re
import shutil
import threading
import time
import uuid
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional

from sqlmodel import Session, select

from core.db import engine
from models import Experience, Job, Resume, Skill, StudentSkill, User
from services.resume_pdf import build_resume_html, render_pdf

EXPORT_DIR = Path(os.getenv("EXPORT_DIR", str(Path(__file__).resolve().parent.parent.parent / "exports")))
MAX_STUDENTS = 20
KEEP_SECONDS = 3600  # 产物保留 1 小时

_tasks: Dict[str, Dict[str, Any]] = {}
_lock = threading.Lock()


def _update(task_id: str, **kw: Any) -> None:
    with _lock:
        if task_id in _tasks:
            _tasks[task_id].update(kw)


def _safe(name: str) -> str:
    return re.sub(r"[^\w\u4e00-\u9fff.-]+", "_", name).strip("_") or "student"


def _cleanup_old() -> None:
    now = time.time()
    if not EXPORT_DIR.exists():
        return
    for p in EXPORT_DIR.iterdir():
        try:
            if now - p.stat().st_mtime > KEEP_SECONDS:
                if p.is_dir():
                    shutil.rmtree(p, ignore_errors=True)
                else:
                    p.unlink(missing_ok=True)
        except OSError:
            pass


def _build_content(db: Session, student: User, job: Optional[Job]) -> Dict[str, Any]:
    """优先用学生针对该岗位保存的简历；没有就按档案即时拼一份"""
    if job is not None:
        r = db.exec(
            select(Resume)
            .where(Resume.student_id == student.id, Resume.job_id == job.id)
            .order_by(Resume.id.desc())
        ).first()
        if r:
            try:
                content = json.loads(r.content or "{}")
                if content.get("summary") or content.get("experiences"):
                    return content
            except Exception:
                pass

    skill_rows = db.exec(
        select(StudentSkill, Skill)
        .join(Skill, StudentSkill.skill_id == Skill.id)
        .where(StudentSkill.student_id == student.id)
    ).all()
    skill_rows.sort(key=lambda x: -x[0].level)
    exps = db.exec(select(Experience).where(Experience.student_id == student.id).order_by(Experience.id)).all()

    title = job.title if job else "实习"
    return {
        "summary": student.intro or f"{student.major or ''}{student.grade or ''}年级学生，求职方向：{title}。",
        "skills": [{"name": s.name, "level": ss.level} for ss, s in skill_rows[:8]],
        "experiences": [
            {
                "id": e.id,
                "type": e.type,
                "title": e.title,
                "role": e.role,
                "period": e.period,
                "bullets": json.loads(e.bullets or "[]"),
            }
            for e in exps
        ],
    }


def _trim_one(content: Dict[str, Any]) -> bool:
    """删掉要点最多那段的最后一条；没有可删的返回 False"""
    target = None
    for e in content.get("experiences") or []:
        bullets = [b for b in (e.get("bullets") or []) if str(b).strip()]
        if len(bullets) > 1 and (target is None or len(bullets) > len(target.get("bullets") or [])):
            target = e
    if target is None:
        return False
    target["bullets"] = (target.get("bullets") or [])[:-1]
    return True


def _run(task_id: str, job_id: int, student_ids: List[int]) -> None:
    task_dir = EXPORT_DIR / task_id
    try:
        task_dir.mkdir(parents=True, exist_ok=True)
        with Session(engine) as db:
            job = db.get(Job, job_id)
            job_title = job.title if job else ""
            for idx, sid in enumerate(student_ids):
                student = db.get(User, sid)
                if not student:
                    _update(task_id, done=idx + 1)
                    continue
                content = _build_content(db, student, job)
                profile = {"name": student.name or student.email, "major": student.major, "grade": student.grade}
                html_str = build_resume_html(content, profile, job_title)
                pdf, pages = render_pdf(html_str)

                # 超过 1 页就自动精简，最多 3 轮
                trims = 0
                while pages > 1 and trims < 3 and _trim_one(content):
                    html_str = build_resume_html(content, profile, job_title)
                    pdf, pages = render_pdf(html_str)
                    trims += 1

                fname = _safe(f"{student.name or 'student'}_{student.id}") + ".pdf"
                (task_dir / fname).write_bytes(pdf)
                del pdf
                gc.collect()
                _update(task_id, done=idx + 1)

        zip_path = EXPORT_DIR / f"{task_id}.zip"
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for p in sorted(task_dir.glob("*.pdf")):
                zf.write(p, arcname=p.name)
        shutil.rmtree(task_dir, ignore_errors=True)
        _update(task_id, status="done", file=str(zip_path))
    except Exception as e:  # 失败要把原因带回前端
        _update(task_id, status="failed", message=f"导出失败：{e}"[:200])


def create_export(job_id: int, student_ids: List[int], teacher_id: int) -> Dict[str, Any]:
    _cleanup_old()
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    task_id = uuid.uuid4().hex[:12]
    task = {
        "task_id": task_id,
        "status": "pending",
        "done": 0,
        "total": len(student_ids),
        "file": None,
        "message": None,
        "teacher_id": teacher_id,
    }
    with _lock:
        _tasks[task_id] = task
    threading.Thread(target=_run, args=(task_id, job_id, student_ids), daemon=True).start()
    return task


def get_task(task_id: str) -> Optional[Dict[str, Any]]:
    with _lock:
        t = _tasks.get(task_id)
        return dict(t) if t else None
