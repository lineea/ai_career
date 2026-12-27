"""种子数据：50 条技能 + 20 条岗位 + 演示账号（幂等，可重复执行）

用法：
  服务器：sudo -u career /opt/career/venv/bin/python /opt/career/app/seed/seed.py
  本地：  cd backend && python seed/seed.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlmodel import Session, func, select  # noqa: E402

from core.db import engine, init_db  # noqa: E402
from core.security import hash_password  # noqa: E402
from models import Job, Skill, User  # noqa: E402

SEED_DIR = Path(__file__).resolve().parent


def seed_users(db: Session) -> User | None:
    """演示账号：教师 + 学生，仅当不存在时创建"""
    demo = [
        ("teacher@demo.local", "teacher123", "teacher", "张老师"),
        ("student@demo.local", "student123", "student", "李同学"),
    ]
    for email, pwd, role, name in demo:
        if not db.exec(select(User).where(User.email == email)).first():
            db.add(User(email=email, password_hash=hash_password(pwd), role=role, name=name))
            print(f"[user] 创建演示账号 {email} / {pwd} ({role})")
    db.commit()
    return db.exec(select(User).where(User.role == "teacher")).first()


def seed_skills(db: Session) -> int:
    existing = {s.name for s in db.exec(select(Skill)).all()}
    items = json.loads((SEED_DIR / "skills.json").read_text(encoding="utf-8"))
    added = 0
    for it in items:
        if it["name"] in existing:
            continue
        db.add(
            Skill(
                name=it["name"],
                category=it["category"],
                aliases=json.dumps(it.get("aliases", []), ensure_ascii=False),
            )
        )
        added += 1
    db.commit()
    return added


def seed_jobs(db: Session, teacher: User | None) -> int:
    total = db.exec(select(func.count()).select_from(Job)).one()
    if total > 0:
        print(f"[job] 已存在 {total} 条岗位，跳过")
        return 0
    jobs = json.loads((SEED_DIR / "jobs.json").read_text(encoding="utf-8"))
    for j in jobs:
        db.add(
            Job(
                title=j.get("title", "未命名岗位"),
                company=j.get("company"),
                city=j.get("city"),
                salary=j.get("salary"),
                jd_text=j["jd_text"],
                start_date=j.get("start_date"),
                duration=j.get("duration"),
                deadline=j.get("deadline"),
                created_by=teacher.id if teacher else None,
            )
        )
    db.commit()
    return len(jobs)


def main() -> None:
    init_db()
    with Session(engine) as db:
        teacher = seed_users(db)
        n_skills = seed_skills(db)
        n_jobs = seed_jobs(db, teacher)
        total_skills = db.exec(select(func.count()).select_from(Skill)).one()
        total_jobs = db.exec(select(func.count()).select_from(Job)).one()
    print(f"[done] 技能 +{n_skills}（共 {total_skills}） 岗位 +{n_jobs}（共 {total_jobs}）")


if __name__ == "__main__":
    main()
