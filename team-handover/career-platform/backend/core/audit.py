"""操作日志：既是安全审计，也是“10 名真实用户”的使用证据来源"""
import json
from typing import Any, Optional

from sqlmodel import Session

from models import AuditLog


def log_action(
    db: Session,
    actor_id: Optional[int],
    action: str,
    target: Optional[str] = None,
    payload: Optional[Any] = None,
) -> None:
    db.add(
        AuditLog(
            actor_id=actor_id,
            action=action,
            target=target,
            payload=json.dumps(payload, ensure_ascii=False) if payload is not None else None,
        )
    )
    db.commit()
