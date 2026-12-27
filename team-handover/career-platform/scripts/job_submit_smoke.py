"""岗位录入冒烟：校友注册 / 校友与学生均可提交岗位 / 非教师不能编辑 / 教师可见可改

注意：会注册一个临时校友（alumni_*@test.local）并创建两条“测试岗位”记录。
用法：python scripts/job_submit_smoke.py
"""
import json, time, urllib.request, urllib.error

BASE = "http://115.159.95.61:8080"


def call(method, path, body=None, token=None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    if data is not None:
        req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            code, text = r.status, r.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        code, text = e.code, e.read().decode("utf-8")
    try:
        return code, json.loads(text)
    except Exception:
        return code, text


suffix = str(int(time.time()))
# 1 校友注册
code, reg = call("POST", "/api/auth/register", {"email": f"alumni_{suffix}@test.local", "password": "test1234", "role": "alumni", "name": "校友测试"})
print("register alumni ->", code, "| role:", reg.get("user", {}).get("role"))
at = reg["access_token"]

# 2 校友录入岗位
code, job = call("POST", "/api/jobs", {"title": "测试岗位-校友提交", "company": "某公司", "city": "深圳", "jd_text": "负责后端接口开发，熟悉 Python 与 MySQL，实习 3 个月。"}, at)
print("alumni create job ->", code, "| id:", job.get("id"))
jid = job["id"]

# 3 学生录入岗位
code, stu = call("POST", "/api/auth/login", {"email": "student@demo.local", "password": "student123"})
st = stu["access_token"]
code, job2 = call("POST", "/api/jobs", {"title": "测试岗位-学生提交", "jd_text": "负责数据分析与报表，熟悉 Excel 与 SQL，每周到岗 4 天。"}, st)
print("student create job ->", code, "| id:", job2.get("id"))

# 4 校友不能编辑 / 下架
code, deny = call("PATCH", f"/api/jobs/{jid}", {"status": "closed"}, at)
print("alumni patch job (expect 403) ->", code, deny)

# 5 校友在学生岗位广场能看到刚提交的岗位
code, lst = call("GET", "/api/jobs?size=50", None, at)
ids = [x["id"] for x in lst.get("items", [])]
print("alumni sees list total ->", lst.get("total"), "| 包含新岗位:", jid in ids, job2["id"] in ids)

# 6 教师能看到并编辑
code, tea = call("POST", "/api/auth/login", {"email": "teacher@demo.local", "password": "teacher123"})
tt = tea["access_token"]
code, lst2 = call("GET", "/api/jobs?size=50", None, tt)
ids2 = [x["id"] for x in lst2.get("items", [])]
print("teacher sees list total ->", lst2.get("total"), "| 包含新岗位:", jid in ids2, job2["id"] in ids2)
code, patched = call("PATCH", f"/api/jobs/{jid}", {"status": "closed"}, tt)
print("teacher patch ->", code, "| status:", patched.get("status"))

# 7 校友 / 学生不能访问教师推荐接口
code, deny2 = call("GET", "/api/teacher/recommend/1", None, at)
print("alumni -> recommend (expect 403) ->", code)
