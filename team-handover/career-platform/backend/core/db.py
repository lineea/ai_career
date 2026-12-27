"""SQLite 连接管理：WAL + busy_timeout + 启动时执行 schema.sql"""
import os
from pathlib import Path

from sqlalchemy import event
from sqlmodel import Session, create_engine

# /opt/career/app/core/db.py -> BASE_DIR = /opt/career/app
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.getenv("DATA_DIR", str(BASE_DIR.parent / "data")))
DB_PATH = DATA_DIR / "app.db"

engine = create_engine(
    f"sqlite:///{DB_PATH}",
    connect_args={"check_same_thread": False, "timeout": 15},
    pool_pre_ping=True,
)


@event.listens_for(engine, "connect")
def _set_pragma(dbapi_conn, _):
    cur = dbapi_conn.cursor()
    cur.execute("PRAGMA journal_mode=WAL;")
    cur.execute("PRAGMA foreign_keys=ON;")
    cur.execute("PRAGMA busy_timeout=15000;")  # 写冲突时等 15 秒，不要立刻报 locked
    cur.close()


def init_db() -> None:
    """建表：schema.sql 全部 IF NOT EXISTS，重复执行安全"""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    schema = (BASE_DIR / "schema.sql").read_text(encoding="utf-8")
    raw = engine.raw_connection()
    try:
        raw.driver_connection.executescript(schema)
        raw.commit()
    finally:
        raw.close()


def get_db():
    with Session(engine) as session:
        yield session
