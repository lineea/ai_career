"""P2 冒烟：用教师账号对岗位 1 调 AI 解析，并模拟“确认保存”后验证学生端可见

注意：会覆盖岗位 1 的技能要求（删掉权重最低的一条后保存）。
用法：python scripts/ai_parse_smoke.py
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
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            code, text = r.status, r.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        code, text = e.code, e.read().decode("utf-8")
    return code, json.loads(text), round(time.time() - t0, 2)


# 教师登录
_, tea, _ = call("POST", "/api/auth/login", {"email": "teacher@demo.local", "password": "teacher123"})
tt = tea["access_token"]

# 用一条真实 JD 测解析
code, res, dt = call("POST", "/api/ai/jd-parse", {"job_id": 1}, tt)
print("jd-parse job1 ->", code, "time", dt, "s")
if code == 200:
    print("matched:", len(res["skills"]), "| unmatched:", len(res["unmatched"]))
    for s in res["skills"]:
        print("  ", s["skill_name"], s["category"], "w=", s["weight"], "must=", s["is_must"], "match=", s["match"], "|", (s["evidence"] or "")[:24])
    print("unmatched:", [(u["name"], u["weight"]) for u in res["unmatched"]])
    print("timing:", res.get("timing"), "education:", res.get("education"))

    # 模拟教师确认：删掉权重最低的一个，保存
    items = [{"skill_id": s["skill_id"], "weight": s["weight"], "is_must": s["is_must"], "evidence": s["evidence"]} for s in res["skills"][:-1]]
    code2, saved, dt2 = call("PUT", "/api/jobs/1/skills", items, tt)
    print("save skills ->", code2, "time", dt2, "s | saved count:", len(saved.get("skills", [])) if code2 == 200 else saved)

    # 学生能看到技能要求
    _, stu, _ = call("POST", "/api/auth/login", {"email": "student@demo.local", "password": "student123"})
    code3, detail, _ = call("GET", "/api/jobs/1", None, stu["access_token"])
    print("student job1 detail ->", code3, "| skills:", len(detail.get("skills", [])))
else:
    print("ERR:", res)
