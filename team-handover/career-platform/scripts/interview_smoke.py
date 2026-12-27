"""P3 面试冒烟：开始 → 3 轮问答 → 结束生成报告 → 读取报告

注意：会在演示学生 student@demo.local 名下新建一条面试记录与报告。
用法：python scripts/interview_smoke.py
"""
import json, time, urllib.request, urllib.error

BASE = "http://115.159.95.61:8080"


def call(method, path, body=None, token=None, timeout=120):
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


_, stu, _ = call("POST", "/api/auth/login", {"email": "student@demo.local", "password": "student123"})
st = stu["access_token"]

# 开始面试
code, start, dt = call("POST", "/api/interview/start", {"job_id": 1, "mode": "voice"}, st)
print("start ->", code, f"({dt}s)", "| id:", start.get("interview_id"), "| stage:", start.get("stage"))
print("Q1:", start.get("question"))
iid = start["interview_id"]

answers = [
    "我叫李同学，是人工智能专业大三学生。平时主要用 Python 做后端开发和数据分析，做过一个校园二手交易平台的后端，也在一家科技公司实习过，负责订单接口的维护。",
    "在这个项目里我用 Python 的 FastAPI 写了商品和订单接口，用 MySQL 设计了三张核心表，还处理了并发下单时的库存扣减问题。",
    "如果接口变慢，我会先看日志和监控定位是数据库慢查询还是代码问题，然后用 explain 分析索引，必要时加缓存或者优化 SQL。",
]

for i, ans in enumerate(answers, 1):
    code, res, dt = call("POST", "/api/interview/turn", {"interview_id": iid, "answer": ans}, st)
    print(f"turn {i} ->", code, f"({dt}s)", "| stage:", res.get("stage"), "| finished:", res.get("finished"))
    print("  Q:", (res.get("question") or "")[:160])
    if res.get("finished"):
        break

# 结束并生成报告
code, rep, dt = call("POST", "/api/interview/finish", {"interview_id": iid}, st)
print("finish ->", code, f"({dt}s)")
print(json.dumps(rep, ensure_ascii=False, indent=1)[:900])

# 再取一次报告（幂等）
code, rep2, _ = call("GET", f"/api/interview/{iid}/report", None, st)
print("GET report ->", code, "| overall:", rep2.get("overall"), "| dims:", len(rep2.get("dimensions", [])))
