"""SQLModel 表模型：与 schema.sql 一一对应，供 ORM 查询使用"""
from datetime import datetime
from typing import Optional

from sqlmodel import Field, SQLModel


def now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


class User(SQLModel, table=True):
    __tablename__ = "users"

    id: Optional[int] = Field(default=None, primary_key=True)
    email: str = Field(index=True, unique=True)
    password_hash: str
    role: str = "student"
    name: Optional[str] = None
    student_no: Optional[str] = None
    major: Optional[str] = None
    grade: Optional[int] = None
    intro: Optional[str] = None
    target_job_id: Optional[int] = None
    created_at: str = Field(default_factory=now_str)


class Skill(SQLModel, table=True):
    __tablename__ = "skills"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(unique=True)
    category: str
    aliases: str = "[]"


class Job(SQLModel, table=True):
    __tablename__ = "jobs"

    id: Optional[int] = Field(default=None, primary_key=True)
    title: str
    company: Optional[str] = None
    city: Optional[str] = None
    salary: Optional[str] = None
    jd_text: str
    start_date: Optional[str] = None
    duration: Optional[str] = None
    deadline: Optional[str] = None
    status: str = "open"
    created_by: Optional[int] = None
    created_at: str = Field(default_factory=now_str)


class JobSkill(SQLModel, table=True):
    __tablename__ = "job_skills"

    job_id: int = Field(foreign_key="jobs.id", primary_key=True)
    skill_id: int = Field(foreign_key="skills.id", primary_key=True)
    weight: float = 0.5
    is_must: int = 0
    evidence: Optional[str] = None


class StudentSkill(SQLModel, table=True):
    __tablename__ = "student_skills"

    student_id: int = Field(foreign_key="users.id", primary_key=True)
    skill_id: int = Field(foreign_key="skills.id", primary_key=True)
    level: int
    evidence: Optional[str] = None


class Experience(SQLModel, table=True):
    __tablename__ = "experiences"

    id: Optional[int] = Field(default=None, primary_key=True)
    student_id: int = Field(foreign_key="users.id")
    type: str = "project"
    title: str
    role: Optional[str] = None
    period: Optional[str] = None
    bullets: str = "[]"
    sort_order: int = 0


class Resume(SQLModel, table=True):
    __tablename__ = "resumes"

    id: Optional[int] = Field(default=None, primary_key=True)
    student_id: int = Field(foreign_key="users.id")
    job_id: Optional[int] = None
    template: str = "classic"
    content: str
    page_count: Optional[float] = None
    updated_at: str = Field(default_factory=now_str)


class Interview(SQLModel, table=True):
    __tablename__ = "interviews"

    id: Optional[int] = Field(default=None, primary_key=True)
    student_id: int = Field(foreign_key="users.id")
    job_id: Optional[int] = None
    mode: str = "voice"
    status: str = "ongoing"
    started_at: str = Field(default_factory=now_str)
    ended_at: Optional[str] = None


class InterviewTurn(SQLModel, table=True):
    __tablename__ = "interview_turns"

    id: Optional[int] = Field(default=None, primary_key=True)
    interview_id: int = Field(foreign_key="interviews.id")
    seq: int
    role: str
    content: str
    eval: Optional[str] = None


class InterviewReport(SQLModel, table=True):
    __tablename__ = "interview_reports"

    interview_id: int = Field(foreign_key="interviews.id", primary_key=True)
    scores: str
    evidence: str
    suggestions: str
    created_at: str = Field(default_factory=now_str)


class AuditLog(SQLModel, table=True):
    __tablename__ = "audit_logs"

    id: Optional[int] = Field(default=None, primary_key=True)
    actor_id: Optional[int] = None
    action: str
    target: Optional[str] = None
    payload: Optional[str] = None
    created_at: str = Field(default_factory=now_str)
