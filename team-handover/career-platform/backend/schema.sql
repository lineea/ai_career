-- AI 职业发展平台 · SQLite 建表脚本（P1）
-- 由 core/db.py 的 init_db() 在服务启动时执行（全部 IF NOT EXISTS，可重复执行）

CREATE TABLE IF NOT EXISTS users (
  id            INTEGER PRIMARY KEY AUTOINCREMENT,
  email         TEXT NOT NULL UNIQUE,
  password_hash TEXT NOT NULL,
  role          TEXT NOT NULL DEFAULT 'student' CHECK (role IN ('student', 'teacher', 'alumni')),
  name          TEXT,
  student_no    TEXT,
  major         TEXT,
  grade         INTEGER,
  intro         TEXT,
  target_job_id INTEGER,
  created_at    TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS skills (
  id       INTEGER PRIMARY KEY AUTOINCREMENT,
  name     TEXT NOT NULL UNIQUE,
  category TEXT NOT NULL,
  aliases  TEXT NOT NULL DEFAULT '[]'
);

CREATE TABLE IF NOT EXISTS jobs (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  title      TEXT NOT NULL,
  company    TEXT,
  city       TEXT,
  salary     TEXT,
  jd_text    TEXT NOT NULL,
  start_date TEXT,
  duration   TEXT,
  deadline   TEXT,
  status     TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'closed')),
  created_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
  created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS job_skills (
  job_id   INTEGER NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
  skill_id INTEGER NOT NULL REFERENCES skills(id) ON DELETE CASCADE,
  weight   REAL NOT NULL DEFAULT 0.5,
  is_must  INTEGER NOT NULL DEFAULT 0,
  evidence TEXT,
  PRIMARY KEY (job_id, skill_id)
);

CREATE TABLE IF NOT EXISTS student_skills (
  student_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  skill_id   INTEGER NOT NULL REFERENCES skills(id) ON DELETE CASCADE,
  level      INTEGER NOT NULL CHECK (level BETWEEN 1 AND 5),
  evidence   TEXT,
  PRIMARY KEY (student_id, skill_id)
);

CREATE TABLE IF NOT EXISTS experiences (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  student_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  type       TEXT NOT NULL DEFAULT 'project',
  title      TEXT NOT NULL,
  role       TEXT,
  period     TEXT,
  bullets    TEXT NOT NULL DEFAULT '[]',
  sort_order INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS resumes (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  student_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  job_id     INTEGER REFERENCES jobs(id) ON DELETE SET NULL,
  template   TEXT NOT NULL DEFAULT 'classic',
  content    TEXT NOT NULL,
  page_count REAL,
  updated_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS interviews (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  student_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  job_id     INTEGER REFERENCES jobs(id) ON DELETE SET NULL,
  mode       TEXT NOT NULL DEFAULT 'voice',
  status     TEXT NOT NULL DEFAULT 'ongoing',
  started_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
  ended_at   TEXT
);

CREATE TABLE IF NOT EXISTS interview_turns (
  id           INTEGER PRIMARY KEY AUTOINCREMENT,
  interview_id INTEGER NOT NULL REFERENCES interviews(id) ON DELETE CASCADE,
  seq          INTEGER NOT NULL,
  role         TEXT NOT NULL,
  content      TEXT NOT NULL,
  eval         TEXT
);

CREATE TABLE IF NOT EXISTS interview_reports (
  interview_id INTEGER PRIMARY KEY REFERENCES interviews(id) ON DELETE CASCADE,
  scores       TEXT NOT NULL,
  evidence     TEXT NOT NULL,
  suggestions  TEXT NOT NULL,
  created_at   TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS audit_logs (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  actor_id   INTEGER,
  action     TEXT NOT NULL,
  target     TEXT,
  payload    TEXT,
  created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE INDEX IF NOT EXISTS idx_jobs_status  ON jobs(status);
CREATE INDEX IF NOT EXISTS idx_jobs_city    ON jobs(city);
CREATE INDEX IF NOT EXISTS idx_turns_interv ON interview_turns(interview_id);
CREATE INDEX IF NOT EXISTS idx_audit_time   ON audit_logs(created_at);
