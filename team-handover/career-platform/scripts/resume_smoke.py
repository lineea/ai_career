"""P3 冒烟：学生技能自评 / 经历 CRUD / AI 简历要点 / 简历保存与权限

注意：会覆盖演示学生 student@demo.local 的技能与经历，并新建一条简历记录。
用法：python scripts/resume_smoke.py
"""
import json, time, urllib.request, urllib.error

BASE = "http://115.159.95.61:8080"


def call(method, path, body=None, token=None, timeout=90):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    if data is not None:
        req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            code, text = r.status, r.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        code, text = e.code, e.read().decode("utf-8")
    return code, json.loads(text), round(time.time() - t0, 2)


def show(tag, code, data, dt=None):
    print(tag, "->", code, (f"({dt}s)" if dt is not None else ""), "|", str(data)[:150])


# 学生登录
_, stu, _ = call("POST", "/api/auth/login", {"email": "student@demo.local", "password": "student123"})
st = stu["access_token"]

# 技能自评（Python 5, MySQL 4, Linux 4, 数据分析 3, Git 3）
sk = call("GET", "/api/skills", None, st)[1]
ids = {s["name"]: s["id"] for s in sk}
mine = [
    {"skill_id": ids["Python"], "level": 5, "evidence": "课程项目主力语言"},
    {"skill_id": ids["MySQL"], "level": 4, "evidence": "做过图书管理系统"},
    {"skill_id": ids["Linux"], "level": 4},
    {"skill_id": ids["数据分析"], "level": 3},
    {"skill_id": ids["Git"], "level": 3},
]
code, saved, _ = call("PUT", "/api/me/skills", mine, st)
show("PUT /api/me/skills", code, [(x["skill_name"], x["level"]) for x in saved])

# 清理旧测试经历（若有）
old = call("GET", "/api/experiences", None, st)[1]
for e in old:
    if e["title"].startswith("测试"):
        call("DELETE", f"/api/experiences/{e['id']}", None, st)

# 新建两条经历
code, e1, _ = call("POST", "/api/experiences", {
    "type": "project", "title": "校园二手交易平台（课程项目）", "role": "后端负责人", "period": "2026-03 ~ 2026-06",
    "bullets": ["使用 FastAPI 与 MySQL 实现商品与订单接口", "负责数据库设计与接口联调"],
}, st)
show("POST /api/experiences#1", code, {"id": e1.get("id"), "title": e1.get("title")})

code, e2, _ = call("POST", "/api/experiences", {
    "type": "internship", "title": "某科技公司 后端开发实习", "role": "实习生", "period": "2026-07 ~ 2026-09",
    "bullets": ["维护订单服务接口，修复 20+ 线上问题"],
}, st)
show("POST /api/experiences#2", code, {"id": e2.get("id"), "title": e2.get("title")})

code, patch, _ = call("PATCH", f"/api/experiences/{e2['id']}", {"role": "后端开发实习生"}, st)
show("PATCH /api/experiences", code, patch.get("role"))

# AI 简历要点
code, draft, dt = call("POST", "/api/ai/resume-draft", {"job_id": 1}, st)
print("POST /api/ai/resume-draft ->", code, f"({dt}s)")
print(json.dumps(draft, ensure_ascii=False, indent=1)[:900])

# 保存简历
content = {
    "summary": draft.get("summary", ""),
    "skills": [{"name": "Python", "level": 5}, {"name": "MySQL", "level": 4}, {"name": "Linux", "level": 4}, {"name": "Git", "level": 3}],
    "experiences": [
        {"id": e1["id"], "type": "project", "title": e1["title"], "role": e1["role"], "period": e1["period"],
         "bullets": next((x["bullets"] for x in draft.get("experiences", []) if x["ref_id"] == str(e1["id"])), e1["bullets"])},
        {"id": e2["id"], "type": "internship", "title": e2["title"], "role": "后端开发实习生", "period": e2["period"],
         "bullets": next((x["bullets"] for x in draft.get("experiences", []) if x["ref_id"] == str(e2["id"])), e2["bullets"])},
    ],
}
code, res, _ = call("POST", "/api/resumes", {"job_id": 1, "template": "classic", "content": content, "page_count": 1.0}, st)
show("POST /api/resumes", code, {"id": res.get("id"), "page_count": res.get("page_count")})
rid = res.get("id")

code, res2, _ = call("PUT", f"/api/resumes/{rid}", {"job_id": 1, "template": "classic", "content": content, "page_count": 1.0}, st)
show("PUT /api/resumes", code, {"id": res2.get("id"), "updated_at": res2.get("updated_at")})

code, lst, _ = call("GET", "/api/resumes?job_id=1", None, st)
show("GET /api/resumes?job_id=1", code, [(r["id"], r["job_id"], r["page_count"]) for r in lst])

# 权限：别的学生不能读这份简历
_, other, _ = call("POST", "/api/auth/register", {"email": "other_" + str(int(time.time())) + "@test.local", "password": "test1234", "role": "student"})
code, deny, _ = call("GET", f"/api/resumes/{rid}", None, other["access_token"])
show("GET others resume (expect 404)", code, deny)
