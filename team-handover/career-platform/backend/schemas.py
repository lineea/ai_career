"""请求 / 响应体定义（Pydantic v2）"""
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


# ---------- 认证 ----------
class RegisterIn(BaseModel):
    email: str
    password: str = Field(min_length=6, max_length=72)
    role: str = "student"
    name: Optional[str] = None

    @field_validator("email")
    @classmethod
    def check_email(cls, v: str) -> str:
        v = v.strip().lower()
        if "@" not in v or len(v) < 5 or v.startswith("@") or v.endswith("@"):
            raise ValueError("邮箱格式不正确")
        return v

    @field_validator("role")
    @classmethod
    def check_role(cls, v: str) -> str:
        if v not in ("student", "teacher", "alumni"):
            raise ValueError("角色只能是 student / teacher / alumni")
        return v


class LoginIn(BaseModel):
    email: str
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    role: str
    name: Optional[str] = None
    student_no: Optional[str] = None
    major: Optional[str] = None
    grade: Optional[int] = None
    intro: Optional[str] = None
    target_job_id: Optional[int] = None


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class UserPatch(BaseModel):
    name: Optional[str] = None
    student_no: Optional[str] = None
    major: Optional[str] = None
    grade: Optional[int] = None
    intro: Optional[str] = None
    target_job_id: Optional[int] = None


# ---------- 技能 ----------
class SkillOut(BaseModel):
    id: int
    name: str
    category: str
    aliases: List[str] = []


class StudentSkillItem(BaseModel):
    skill_id: int
    level: int = Field(ge=1, le=5)
    evidence: Optional[str] = None


class StudentSkillOut(BaseModel):
    skill_id: int
    skill_name: str
    category: str
    level: int
    evidence: Optional[str] = None


# ---------- 岗位 ----------
class JobIn(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    company: Optional[str] = None
    city: Optional[str] = None
    salary: Optional[str] = None
    jd_text: str = Field(min_length=10)
    start_date: Optional[str] = None
    duration: Optional[str] = None
    deadline: Optional[str] = None


class JobPatch(BaseModel):
    title: Optional[str] = None
    company: Optional[str] = None
    city: Optional[str] = None
    salary: Optional[str] = None
    jd_text: Optional[str] = None
    start_date: Optional[str] = None
    duration: Optional[str] = None
    deadline: Optional[str] = None
    status: Optional[str] = None

    @field_validator("status")
    @classmethod
    def check_status(cls, v):
        if v is not None and v not in ("open", "closed"):
            raise ValueError("status 只能是 open 或 closed")
        return v


class JobSkillOut(BaseModel):
    skill_id: int
    skill_name: str
    category: str
    weight: float
    is_must: bool
    evidence: Optional[str] = None


class JobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    company: Optional[str] = None
    city: Optional[str] = None
    salary: Optional[str] = None
    jd_text: str
    start_date: Optional[str] = None
    duration: Optional[str] = None
    deadline: Optional[str] = None
    status: str
    created_by: Optional[int] = None
    created_at: str


class JobDetail(JobOut):
    skills: List[JobSkillOut] = []


class JobListOut(BaseModel):
    items: List[JobOut]
    total: int
    page: int
    size: int


class JobSkillIn(BaseModel):
    skill_id: int
    weight: float = 0.5
    is_must: bool = False
    evidence: Optional[str] = None


# ---------- AI 解析 ----------
class ParseIn(BaseModel):
    job_id: int


class ParseSkillOut(BaseModel):
    skill_id: int
    skill_name: str
    category: str
    weight: float
    is_must: bool
    evidence: Optional[str] = None
    match: str  # exact / contains / fuzzy


class UnmatchedSkillOut(BaseModel):
    name: str
    weight: float
    is_must: bool
    evidence: Optional[str] = None


class ParseOut(BaseModel):
    job_id: int
    skills: List[ParseSkillOut]
    unmatched: List[UnmatchedSkillOut]
    timing: Optional[dict] = None
    education: Optional[dict] = None


# ---------- 项目经历 ----------
class ExperienceIn(BaseModel):
    type: str = "project"
    title: str = Field(min_length=1, max_length=100)
    role: Optional[str] = None
    period: Optional[str] = None
    bullets: List[str] = []
    sort_order: int = 0

    @field_validator("type")
    @classmethod
    def check_type(cls, v: str) -> str:
        if v not in ("project", "internship"):
            raise ValueError("type 只能是 project 或 internship")
        return v


class ExperiencePatch(BaseModel):
    type: Optional[str] = None
    title: Optional[str] = None
    role: Optional[str] = None
    period: Optional[str] = None
    bullets: Optional[List[str]] = None
    sort_order: Optional[int] = None


class ExperienceOut(BaseModel):
    id: int
    type: str
    title: str
    role: Optional[str] = None
    period: Optional[str] = None
    bullets: List[str] = []
    sort_order: int = 0


# ---------- 简历 ----------
class ResumeDraftIn(BaseModel):
    job_id: int


class ResumeDraftExp(BaseModel):
    ref_id: str
    bullets: List[str]


class ResumeDraftOut(BaseModel):
    summary: str
    experiences: List[ResumeDraftExp]


class ResumeIn(BaseModel):
    job_id: Optional[int] = None
    template: str = "classic"
    content: dict
    page_count: Optional[float] = None


class ResumeOut(BaseModel):
    id: int
    job_id: Optional[int] = None
    template: str
    content: dict
    page_count: Optional[float] = None
    updated_at: str


# ---------- 模拟面试 ----------
class InterviewStartIn(BaseModel):
    job_id: int
    mode: str = "voice"


class InterviewStartOut(BaseModel):
    interview_id: int
    question: str
    seq: int
    stage: Optional[str] = None


class InterviewTurnIn(BaseModel):
    interview_id: int
    answer: str = Field(min_length=1, max_length=2000)


class InterviewTurnOut(BaseModel):
    interview_id: int
    question: Optional[str] = None
    seq: int
    stage: Optional[str] = None
    finished: bool = False


class InterviewFinishIn(BaseModel):
    interview_id: int


class ReportDimensionOut(BaseModel):
    name: str
    score: float
    evidence: List[str] = []


class InterviewReportOut(BaseModel):
    interview_id: int
    overall: float
    dimensions: List[ReportDimensionOut]
    suggestions: List[str]
    finished_at: Optional[str] = None


# ---------- 匹配与推荐 ----------
class MatchGapOut(BaseModel):
    skill_id: int
    skill_name: str
    weight: float
    is_must: bool
    job_count: int


class MatchOut(BaseModel):
    job_id: int
    score: float
    breakdown: dict
    hit: int
    total: int
    gaps: List[MatchGapOut]
    time_note: str


class RecommendItem(MatchOut):
    student_id: int
    name: str
    major: Optional[str] = None
    grade: Optional[int] = None
    skill_count: int = 0


class RecommendOut(BaseModel):
    job_id: int
    items: List[RecommendItem]


class ExportIn(BaseModel):
    job_id: int
    student_ids: List[int]


class ExportTaskOut(BaseModel):
    task_id: str
    status: str
    done: int
    total: int
    download_url: Optional[str] = None
    message: Optional[str] = None
