"""P1 接口冒烟测试：对本机部署的线上服务跑一遍 15 项检查

注意：会向数据库写入一条测试用户与一条测试岗位（标题含“测试岗位-后端实习”），
跑完如需清理，可手动删除；演示前建议不要重复运行。

用法：python scripts/api_smoke.py
"""
import json, urllib.request, urllib.error, random, string

BASE = "http://115.159.95.61:8080"


def call(method, path, body=None, token=None, expect=None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    if data is not None:
        req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            code, text = r.status, r.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        code, text = e.code, e.read().decode("utf-8")
    try:
        parsed = json.loads(text)
    except Exception:
        parsed = text[:200]
    ok = (expect is None) or (code == expect)
    print(("PASS" if ok else "FAIL"), method, path, "->", code, "|", str(parsed)[:160])
    return code, parsed


# 1 健康检查
call("GET", "/api/health", expect=200)

# 2 登录失败
call("POST", "/api/auth/login", {"email": "student@demo.local", "password": "wrong"}, expect=401)

# 3 学生登录
_, stu = call("POST", "/api/auth/login", {"email": "student@demo.local", "password": "student123"}, expect=200)
st = stu["access_token"]
print("   student role:", stu["user"]["role"])

# 4 岗位列表 / 详情
_, jobs = call("GET", "/api/jobs?page=1&size=10", token=st, expect=200)
print("   total jobs:", jobs.get("total"), "| first:", jobs["items"][0]["title"] if jobs.get("items") else None)
_, detail = call("GET", "/api/jobs/1", token=st, expect=200)
print("   detail title:", detail.get("title"), "| skills:", len(detail.get("skills", [])))

# 5 搜索
_, s = call("GET", "/api/jobs?q=%E7%AE%97%E6%B3%95", token=st, expect=200)
print("   search '算法' total:", s.get("total"))

# 6 技能字典
_, sk = call("GET", "/api/skills", token=st, expect=200)
print("   skills count:", len(sk))

# 7 未登录访问
call("GET", "/api/jobs", expect=401)

# 8 注册新用户
suffix = "".join(random.choices(string.ascii_lowercase + string.digits, k=6))
_, reg = call("POST", "/api/auth/register", {"email": f"t_{suffix}@test.local", "password": "test1234", "role": "student", "name": "测试用户"}, expect=201)
nt = reg["access_token"]

# 9 学生也能录入岗位（原文：老师、在校生、校友均可录入），但不能编辑 / 下架
_, sj = call("POST", "/api/jobs", {"title": "测试岗位-学生提交", "jd_text": "这是一段用于测试的岗位描述文本"}, token=nt, expect=201)
call("PATCH", f"/api/jobs/{sj['id']}", {"status": "closed"}, token=nt, expect=403)

# 10 学生改自己的档案
call("PATCH", "/api/me", {"major": "人工智能", "grade": 3}, token=nt, expect=200)

# 11 学生写技能自评
_, mysk = call("PUT", "/api/me/skills", [{"skill_id": 1, "level": 4, "evidence": "课程项目用过"}, {"skill_id": 9, "level": 3}], token=nt, expect=200)
print("   my skills:", [(x["skill_name"], x["level"]) for x in mysk])
call("GET", "/api/me/skills", token=nt, expect=200)

# 12 教师登录并建岗位
_, tea = call("POST", "/api/auth/login", {"email": "teacher@demo.local", "password": "teacher123"}, expect=200)
tt = tea["access_token"]
_, newjob = call("POST", "/api/jobs", {
    "title": "测试岗位-后端实习",
    "company": "测试公司",
    "city": "上海",
    "salary": "200-300元/天",
    "jd_text": "负责后端接口开发，熟悉 Python 与 MySQL，实习 3 个月，2026-03 到岗。",
    "start_date": "2026-03",
    "duration": "3个月",
}, token=tt, expect=201)
jid = newjob["id"]

# 13 教师编辑（下架）
call("PATCH", f"/api/jobs/{jid}", {"status": "closed", "salary": "250-300元/天"}, token=tt, expect=200)

# 14 下架后学生看不到
_, lst = call("GET", "/api/jobs?size=50", token=st, expect=200)
print("   student visible total:", lst.get("total"), "| 包含下架岗位:", any(x["id"] == jid for x in lst["items"]))
call("GET", f"/api/jobs/{jid}", token=st, expect=404)

# 15 教师能看到 closed
_, lst2 = call("GET", "/api/jobs?size=50&status=closed", token=tt, expect=200)
print("   teacher closed total:", lst2.get("total"))
