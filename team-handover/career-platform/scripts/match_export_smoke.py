"""P4 冒烟：匹配度 / 教师推荐 / 批量导出 ZIP / 鉴权下载 / 审计日志 CSV

注意：会注册一个临时学生（exp_*@test.local）并生成导出包；跑完可手动清理。
用法：python scripts/match_export_smoke.py
"""
import io, json, time, urllib.request, urllib.error, zipfile

BASE = "http://115.159.95.61:8080"


def call(method, path, body=None, token=None, timeout=120, raw=False):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    if data is not None:
        req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            b = r.read()
            code = r.status
            ctype = r.headers.get("Content-Type", "")
    except urllib.error.HTTPError as e:
        b = e.read()
        code = e.code
        ctype = ""
    dt = round(time.time() - t0, 2)
    if raw:
        return code, b, ctype, dt
    try:
        return code, json.loads(b.decode("utf-8")), dt
    except Exception:
        return code, b[:200], dt


_, stu, _ = call("POST", "/api/auth/login", {"email": "student@demo.local", "password": "student123"})
st = stu["access_token"]
_, tea, _ = call("POST", "/api/auth/login", {"email": "teacher@demo.local", "password": "teacher123"})
tt = tea["access_token"]

# 1 学生匹配度
code, m, dt = call("GET", "/api/match/1", None, st)
print("GET /api/match/1 ->", code, f"({dt}s)")
print("  score:", m.get("score"), "| hit:", m.get("hit"), "/", m.get("total"))
print("  breakdown:", m.get("breakdown"))
print("  gaps:", [(g["skill_name"], g["weight"], g["job_count"]) for g in m.get("gaps", [])])
print("  time_note:", m.get("time_note"))

# 2 教师推荐
code, rec, dt = call("GET", "/api/teacher/recommend/1", None, tt)
print("GET /api/teacher/recommend/1 ->", code, f"({dt}s)")
for it in rec.get("items", []):
    print("  ", it["student_id"], it["name"], "score=", it["score"], "skills=", it["skill_count"], "gaps=", [g["skill_name"] for g in it["gaps"]][:3])

# 3 学生不能访问教师接口
code, deny, _ = call("GET", "/api/teacher/recommend/1", None, st)
print("student -> recommend (expect 403):", code, deny)

# 4 批量导出（2 个学生：演示学生 + 再注册一个补齐档案的测试学生）
_, other, _ = call("POST", "/api/auth/register", {"email": f"exp_{int(time.time())}@test.local", "password": "test1234", "role": "student", "name": "测试导出同学"})
ot = other["access_token"]
call("PATCH", "/api/me", {"major": "软件工程", "grade": 4}, ot)
sk = call("GET", "/api/skills", None, ot)[1]
ids = {s["name"]: s["id"] for s in sk}
call("PUT", "/api/me/skills", [{"skill_id": ids["Python"], "level": 4}, {"skill_id": ids["MySQL"], "level": 3}], ot)
call("POST", "/api/experiences", {"type": "project", "title": "课程设计：图书管理系统", "role": "后端", "period": "2026-03 ~ 2026-06", "bullets": ["用 Python 与 MySQL 实现借阅与查询接口", "负责数据库表结构设计"]}, ot)

student_ids = [2, other["user"]["id"]]
code, task, dt = call("POST", "/api/teacher/export", {"job_id": 1, "student_ids": student_ids}, tt)
print("POST /api/teacher/export ->", code, f"({dt}s)", task)
tid = task.get("task_id")

for _ in range(40):
    time.sleep(1)
    code, stt, _ = call("GET", f"/api/teacher/export/{tid}", None, tt)
    if stt.get("status") in ("done", "failed"):
        break
print("poll ->", stt)

if stt.get("status") == "done":
    code, blob, ctype, dt = call("GET", f"/api/teacher/export/{tid}/download", None, tt, raw=True)
    print("download ->", code, ctype, len(blob), "bytes", f"({dt}s)")
    zf = zipfile.ZipFile(io.BytesIO(blob))
    for info in zf.infolist():
        data = zf.read(info.filename)
        print("  ", info.filename, info.file_size, "bytes | pdf header:", data[:5])

# 5 未登录下载被拒
code, blob, ctype, dt = call("GET", f"/api/teacher/export/{tid}/download", None, None, raw=True)
print("download without token (expect 401):", code)

# 6 审计日志 CSV
code, blob, ctype, dt = call("GET", "/api/audit-logs?limit=5", None, tt, raw=True)
print("GET /api/audit-logs ->", code, ctype, "| lines:", len(blob.decode("utf-8-sig").splitlines()))
print(blob.decode("utf-8-sig").splitlines()[:3])
