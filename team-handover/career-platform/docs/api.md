# 接口清单（API 参考）

> 服务地址：`http://115.159.95.61:8080`（Nginx 把 `/api/` 反代到后端 `127.0.0.1:8001`）
> 交互式文档（Swagger UI）：`http://115.159.95.61:8080/api/docs`；OpenAPI JSON：`/api/openapi.json`
> 最后更新：2026-12-21 · 共 34 个接口

## 约定

- **认证**：除标注「公开」外，请求头需带 `Authorization: Bearer <access_token>`（登录接口返回，有效期 7 天）。
- **权限**：`登录` = 任意已登录用户；`本人` = 只能操作自己的数据（越权返回 404）；`教师` = 角色为 `teacher`（否则 403）。
- **错误格式**：`{"detail": "错误说明"}`；参数校验失败为 422，`detail` 是数组。
- **列表分页**：岗位列表返回 `{items, total, page, size}`，其余列表直接返回数组。
- **时间**：`created_at` / `updated_at` / `finished_at` 均为本地时间字符串 `YYYY-MM-DD HH:MM:SS`。

---

## 1. 认证与个人

| 方法 | 路径 | 权限 | 说明 |
|---|---|---|---|
| POST | `/api/auth/register` | 公开 | 注册。body: `email`、`password`（6–72 位）、`role`（`student` / `teacher` / `alumni`）、`name` 可选。返回 `{access_token, token_type, user}` |
| POST | `/api/auth/login` | 公开 | 登录。body: `email`、`password`。返回同上 |
| GET | `/api/me` | 登录 | 当前用户信息（含 `target_job_id`、`major`、`grade`、`intro`） |
| PATCH | `/api/me` | 登录 | 修改 `name` / `student_no` / `major` / `grade`（1–4）/ `intro` / `target_job_id` |

## 2. 技能

| 方法 | 路径 | 权限 | 说明 |
|---|---|---|---|
| GET | `/api/skills` | 登录 | 技能字典（50 条，含 `category` 与 `aliases`） |
| GET | `/api/me/skills` | 登录 | 我的技能自评列表 |
| PUT | `/api/me/skills` | 登录 | 覆盖保存我的技能：`[{skill_id, level(1–5), evidence?}]` |

## 3. 项目 / 实习经历

| 方法 | 路径 | 权限 | 说明 |
|---|---|---|---|
| GET | `/api/experiences` | 登录 | 我的经历列表（按 `sort_order, id`） |
| POST | `/api/experiences` | 登录 | 新建：`{type: project\|internship, title, role?, period?, bullets: string[], sort_order?}` |
| PATCH | `/api/experiences/{exp_id}` | 本人 | 局部修改（字段均可选） |
| DELETE | `/api/experiences/{exp_id}` | 本人 | 删除 |

## 4. 岗位

| 方法 | 路径 | 权限 | 说明 |
|---|---|---|---|
| GET | `/api/jobs` | 登录 | 列表。query: `q`（标题/公司/城市模糊）、`city`、`status`、`page`（默认 1）、`size`（默认 10，≤50）。**非教师只能看到 `open`**；教师可看全部并按 `status` 过滤 |
| POST | `/api/jobs` | 登录 | 录入岗位需求（教师、在校生、校友均可）。body: `title`、`jd_text`（≥10 字）、`company` / `city` / `salary` / `start_date` / `duration` / `deadline` 可选 |
| GET | `/api/jobs/{job_id}` | 登录 | 岗位详情，含 `skills`（技能要求列表）；已下架岗位对非教师返回 404 |
| PATCH | `/api/jobs/{job_id}` | 教师 | 编辑字段，或 `status: open\|closed` 上下架 |
| PUT | `/api/jobs/{job_id}/skills` | 教师 | 覆盖保存技能要求：`[{skill_id, weight(0–1), is_must, evidence?}]` |

## 5. 简历

| 方法 | 路径 | 权限 | 说明 |
|---|---|---|---|
| GET | `/api/resumes` | 登录 | 我的简历列表，可选 `?job_id=` 过滤（按 id 倒序） |
| POST | `/api/resumes` | 登录 | 新建：`{job_id?, template: "classic", content: {...}, page_count?}` |
| GET | `/api/resumes/{resume_id}` | 本人 | 读取（`content` 为 JSON 对象） |
| PUT | `/api/resumes/{resume_id}` | 本人 | 更新同上字段 |

`content` 结构：

```json
{
  "summary": "一句话简介",
  "skills": [{"name": "Python", "level": 5}],
  "experiences": [{"id": 1, "type": "project", "title": "...", "role": "...", "period": "...", "bullets": ["..."]}]
}
```

## 6. 模拟面试

| 方法 | 路径 | 权限 | 说明 |
|---|---|---|---|
| POST | `/api/interview/start` | 登录 | 开始面试：`{job_id, mode?}`。建档并返回第一题 `{interview_id, question, seq, stage}` |
| POST | `/api/interview/turn` | 本人 | 提交回答：`{interview_id, answer}`。返回下一题 `{question, seq, stage, finished}`；达到 8 轮回答或模型判定结束时 `finished=true`、`question=null` |
| POST | `/api/interview/finish` | 本人 | 结束并生成报告（幂等：重复调用返回同一份）。报告由各轮评价聚合：维度均分、原话证据、建议 |
| GET | `/api/interview/{interview_id}/report` | 本人 | 读取报告 `{interview_id, overall, dimensions:[{name, score, evidence}], suggestions, finished_at}`；未结束时 404 |

## 7. 匹配与推荐

| 方法 | 路径 | 权限 | 说明 |
|---|---|---|---|
| GET | `/api/match/{job_id}` | 登录 | 我的匹配度：`{score(0–100), breakdown:{coverage, proficiency, condition}, hit, total, gaps:[{skill_id, skill_name, weight, is_must, job_count}], time_note}` |
| GET | `/api/teacher/recommend/{job_id}` | 教师 | 全部学生按匹配分降序，每项含匹配明细与 `skill_count` |
| POST | `/api/teacher/export` | 教师 | 创建批量导出任务：`{job_id, student_ids: number[]}`（去重，1–20 人）。返回 `{task_id, status, done, total}` |
| GET | `/api/teacher/export/{task_id}` | 教师 | 轮询任务：`{task_id, status: pending\|done\|failed, done, total, download_url?, message?}` |
| GET | `/api/teacher/export/{task_id}/download` | 教师 | 下载 ZIP（需带 Authorization 头；文件保留 1 小时） |
| GET | `/api/audit-logs` | 教师 | 导出使用记录 CSV（`?limit=`，默认 1000，上限 5000；带 BOM） |

匹配公式：`score = 100 × (0.60×技能覆盖 + 0.25×熟练度 + 0.15×条件符合度)`。
熟练度系数：等级 ≥4 记 1.0，3 记 0.6，≤2 记 0.3；条件符合度按年级、实习时长与招聘截止日计算。

## 8. AI 能力

| 方法 | 路径 | 权限 | 说明 |
|---|---|---|---|
| POST | `/api/ai/jd-parse` | 教师 | 解析指定岗位的 JD 文本（`{job_id}`），返回对齐后的技能候选 `skills` 与未识别词 `unmatched`（**不写库**，教师确认后调 `PUT /api/jobs/{id}/skills`） |
| POST | `/api/ai/resume-draft` | 登录 | 按学生档案 + 目标岗位生成简历要点：`{job_id}` → `{summary, experiences:[{ref_id, bullets}]}`（不写库） |

AI 调用失败统一返回 **502**，`detail` 为错误说明；`AI_MODE=mock` 时返回预置样例，不访问外部服务。

## 9. 系统

| 方法 | 路径 | 权限 | 说明 |
|---|---|---|---|
| GET | `/api/health` | 公开 | `{status: "ok", service: "career-api", version, ai_mode}` |
| GET | `/api/ping` | 公开 | `{pong: true}` |
| GET | `/api/docs` | 公开 | Swagger UI（可直接在线试接口，需手动填 Bearer token） |
| GET | `/api/openapi.json` | 公开 | OpenAPI 3 描述 |

---

## 权限速查

| 角色 | 能做什么 |
|---|---|
| `student`（在校生） | 看岗位、设目标岗位、技能自评、写经历、生成/保存简历、模拟面试、看匹配度、**提交岗位需求** |
| `alumni`（校友） | 同在校生（不含“推荐学生”列表） |
| `teacher`（教师） | 岗位管理（新建/编辑/上下架/AI 解析技能）、推荐学生、批量导出简历、导出审计日志 |
