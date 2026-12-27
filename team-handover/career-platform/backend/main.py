"""AI 职业发展平台 · 后端入口"""
from contextlib import asynccontextmanager

from fastapi import FastAPI

from core.config import settings
from core.db import init_db
from routers import ai, auth, experiences, interview, jobs, match, me, resumes, skills, teacher


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()  # 建表（schema.sql 全部 IF NOT EXISTS，重复执行安全）
    yield


app = FastAPI(
    title=settings.APP_NAME + " API",
    version=settings.VERSION,
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

app.include_router(auth.router)
app.include_router(me.router)
app.include_router(skills.router)
app.include_router(experiences.router)
app.include_router(jobs.router)
app.include_router(resumes.router)
app.include_router(interview.router)
app.include_router(match.router)
app.include_router(teacher.router)
app.include_router(teacher.audit_router)
app.include_router(ai.router)


@app.get("/api/health")
def health():
    """健康检查：Nginx 反代与 systemd 都靠它判断服务是否活着"""
    return {
        "status": "ok",
        "service": "career-api",
        "version": settings.VERSION,
        "ai_mode": settings.AI_MODE,
    }


@app.get("/api/ping")
def ping():
    return {"pong": True}
