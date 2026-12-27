"""学生端：我的匹配度与差距清单"""
from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from core.db import get_db
from core.security import current_user
from models import Job, User
from schemas import MatchOut
from services.match import compute_match

router = APIRouter(prefix="/api", tags=["match"])


@router.get("/match/{job_id}", response_model=MatchOut)
def my_match(job_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="岗位不存在")
    return compute_match(db, user, job)
