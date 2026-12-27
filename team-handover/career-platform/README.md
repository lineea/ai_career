# AI 职业发展平台（career-platform）

面向高校学生的 AI 职业发展与面试指导 Web 应用：教师发布岗位需求，AI 解析技能要求；学生自评技能、生成一页简历、与 AI 面试官模拟面试并拿到评分报告；教师按匹配度推荐学生并批量导出定制简历。

> 课程大作业项目 · 2026-12

---

## 在线访问

| 项 | 地址 |
|---|---|
| 站点 | **http://115.159.95.61:8080** |
| 接口文档（Swagger） | http://115.159.95.61:8080/api/docs |
| 健康检查 | http://115.159.95.61:8080/api/health |

### 演示账号

| 邮箱 | 密码 | 角色 | 姓名 |
|---|---|---|---|
| `teacher@demo.local` | `teacher123` | 教师 | 张老师 |
| `student@demo.local` | `student123` | 学生 | 李同学（人工智能，大三） |
| `wang@demo.local` | `student123` | 学生 | 王同学（软件工程，大四） |

注册页也支持自行注册三种角色：在校学生 / 教师 / 已毕业校友。

---

## 功能清单

| # | 功能 | 学生端入口 | 教师端入口 |
|---|---|---|---|
| 1 | 师生（含校友）注册、登录 | 登录页 | 登录页 |
| 2 | 岗位需求录入（老师、在校生、校友均可） | 岗位广场 →「+ 提交岗位需求」 | 岗位管理 →「+ 新建岗位」 |
| 3 | AI 分析 JD 抽取技能 + 教师校正 | 岗位详情（技能要求） | 岗位管理 → 编辑 →「AI 解析技能」 |
| 4 | 学生技能自评（50 项，1–5 级 + 证据） | 我的档案 | — |
| 5 | AI 生成简历要点、可编辑、A4 一页、打印/导出 | 简历工坊 | — |
| 6 | AI 模拟面试（朗读 + 语音/打字作答，8 轮，专业 + 行为） | 岗位详情 →「开始模拟面试」 | — |
| 7 | 按时间/技能匹配推荐 + 批量导出定制简历 ZIP | 岗位详情 →「我的匹配度」 | 岗位管理 →「推荐」→ 批量导出 |
| 8 | 低年级引导（目标岗位 + 技能差距清单） | 岗位详情 →「我的匹配度」缺口标签 | — |

其他：使用记录审计日志（教师导出 CSV）、`AI_MODE=mock` 演示兜底、电脑/手机（390 px 已验证）均可用。

---

## 技术栈

| 层 | 选型 |
|---|---|
| 前端 | Vue 3 + Vue Router + Vite 6，手写轻量组件（未引入 UI 库，构建后 gzip ≈ 46 KB），hash 路由 |
| 后端 | FastAPI + SQLModel + SQLite（WAL / 外键 / busy_timeout 15s），JWT（7 天）+ bcrypt，单进程 uvicorn |
| AI | DeepSeek（OpenAI 兼容接口，`deepseek-flash`）：JD 技能解析、简历要点、面试官多轮对话；`AI_MODE=mock` 时用预置样例 |
| 技能对齐 | 三级漏斗：精确（名称/别名）→ 包含（最长键优先）→ 编辑距离 ≤2 → 未识别 |
| 语音 | 浏览器 Web Speech API：`speechSynthesis` 朗读问题 + `SpeechRecognition` 语音作答（不支持时自动切打字） |
| 导出 | 服务端 WeasyPrint 70 渲染 PDF → zipfile 打包；浏览器端 `@page A4` 打印 |
| 部署 | 腾讯云轻量 2C2G · Ubuntu 24.04 · systemd（`career.service`）+ Nginx（8080 反代 /api） |

架构取舍（为何不用 Supabase / Dify 自建平台）与完整设计见 [docs/dev-spec/](docs/dev-spec/career-platform-dev-spec.html)。

---

## 目录结构

```
career-platform/
├── README.md                 本文件
├── .gitignore
├── docs/
│   ├── server.md             服务器登录方式、目录、运维、更新部署、备份
│   ├── api.md                34 个接口清单与权限速查
│   ├── dev-spec/             开发文档（架构图、ER、Prompt、排期）
│   └── assessment/           初版工程量评估报告
├── backend/
│   ├── main.py               FastAPI 入口（/api/health、路由注册、启动建表）
│   ├── models.py             11 张表的 SQLModel 模型
│   ├── schemas.py            请求/响应体（Pydantic v2）
│   ├── schema.sql            建表 SQL（全部 IF NOT EXISTS）
│   ├── requirements.txt      Python 依赖
│   ├── .env.example          环境变量模板（复制为 .env 填写）
│   ├── core/                 config 配置 / db 连接与建表 / security JWT+bcrypt / audit 审计日志
│   ├── routers/              auth、me、skills、experiences、jobs、resumes、interview、match、teacher、ai
│   ├── services/             align 技能对齐 / match 匹配算分 / resume_pdf 简历模板 / export 批量导出任务
│   ├── ai/                   client 模型调用 / prompts 三份 Prompt / functions 三个功能函数 + mock
│   └── seed/                 skills.json(50 条) + jobs.json(20 条) + seed.py 种子脚本
├── frontend/
│   ├── index.html / vite.config.js / package.json
│   └── src/
│       ├── main.js / App.vue / router.js / store.js / api.js / styles.css
│       └── views/            Login、Jobs、JobDetail、JobSubmit、Profile、Resume、Interview、Report、TeacherJobs、TeacherJobEdit、Recommend
├── deploy/
│   ├── career.service        systemd 单元
│   └── nginx-career.conf     Nginx 站点配置
└── scripts/                  6 个冒烟测试脚本（直连线上地址）
```

---

## 本地开发

### 后端

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

copy .env.example .env
# 编辑 .env：填 SECRET_KEY（python -c "import secrets; print(secrets.token_urlsafe(48))"）和 LLM_API_KEY

uvicorn main:app --reload --port 8001
```

- 启动时自动执行 `schema.sql` 建表，数据库默认在 `career-platform/data/app.db`（可用环境变量 `DATA_DIR` 改）。
- 初始化种子数据：`python seed/seed.py`（幂等，可重复执行）。
- 本地没配 `LLM_API_KEY` 时把 `AI_MODE=mock`，三个 AI 功能会返回预置样例。

### 前端

```powershell
cd frontend
npm install --registry=https://registry.npmmirror.com
npm run dev        # http://localhost:5173 ，/api 已由 Vite 代理到 127.0.0.1:8001
npm run build      # 产物在 dist/，部署时只传 dist
```

---

## 测试脚本（`scripts/`）

| 脚本 | 覆盖内容 |
|---|---|
| `api_smoke.py` | 注册/登录/越权 403/岗位 CRUD 与上下架可见性（15 项） |
| `ai_parse_smoke.py` | JD 解析 → 技能对齐 → 教师保存技能要求 |
| `resume_smoke.py` | 技能自评、经历 CRUD、AI 简历要点、简历保存/读取/越权 404 |
| `interview_smoke.py` | 开始 → 3 轮问答 → 结束 → 报告聚合 → 读取报告 |
| `match_export_smoke.py` | 匹配度、教师推荐、批量导出 ZIP、未登录下载 401、审计 CSV |
| `job_submit_smoke.py` | 校友注册、学生/校友提交岗位、非教师不可改、教师可见可改 |

用法：`python scripts/xxx_smoke.py`（脚本内 `BASE` 指向线上 `http://115.159.95.61:8080`）。
⚠️ 脚本会往线上库写测试数据（部分会注册 `*_@test.local` 临时账号），跑完按各脚本顶部注释清理，或先备份数据库。

---

## 部署（摘要）

服务器 `115.159.95.61`，登录用户 `ubuntu`，密钥 `whj.pem`（本地位于工作区 `.ssh/whj.pem`）。完整步骤见 **[docs/server.md](docs/server.md)**，要点：

- 后端：`scp` 整个 `backend/` 到 `/tmp` → 拷到 `/opt/career/app/` → `chown career` → `systemctl restart career`
- 前端：**本地** `npm run build` → 只传 `dist/` 到 `/opt/career/frontend/`（不要在服务器上构建，2 GB 内存会 OOM）
- 依赖安装用清华镜像；新增系统库见 `docs/server.md` 第 3.3 节

---

## 环境变量

| 变量 | 默认 | 说明 |
|---|---|---|
| `SECRET_KEY` | `dev-only-change-me` | JWT 签名密钥（生产必须改） |
| `LLM_API_KEY` | 空 | DeepSeek API Key |
| `LLM_BASE_URL` | `https://api.deepseek.com` | OpenAI 兼容地址 |
| `LLM_MODEL` | `deepseek-flash` | 模型名 |
| `AI_MODE` | `live` | `live` 调真实模型；`mock` 返回预置样例 |
| `DATA_DIR` | `<项目>/data` | SQLite 所在目录（`app.db`） |
| `EXPORT_DIR` | `<项目>/exports` | 批量导出 ZIP 临时目录 |

服务器上的 `.env` 在 `/opt/career/app/.env`（权限 600），本地备份在 `.ssh/app.env`。**两者都不要提交 Git。**

---

## 已知限制

1. **语音作答依赖浏览器**：Chrome 的 `SpeechRecognition` 走 Google 服务，国内网络可能识别失败；此时面试官仍会朗读问题（`speechSynthesis` 本地可用），学生打字作答即可。
2. **单场面试**：8 轮（自我介绍 1 + 技术 4 + 项目 2 + 行为 1），未做“一面 / 二面”。
3. **简历页数**：页面上“约 1 页”为前端 `scrollHeight` 测量；服务端导出的 PDF 实测 1 页；浏览器最终打印以 Ctrl+P 预览为准。
4. **无域名无 HTTPS**：`http://IP:8080` 访问。
5. **不做独立手机端**：响应式 H5，390×844 视口已验证无横向溢出。
6. **批量导出**：单次上限 20 人，串行渲染，产物保留 1 小时。

---

## 文档索引

| 文档 | 位置 | 内容 |
|---|---|---|
| 服务器与部署说明 | [docs/server.md](docs/server.md) | 登录方式、目录布局、运维命令、更新部署、数据库备份、踩坑记录 |
| 接口清单 | [docs/api.md](docs/api.md) | 34 个接口、权限速查、匹配公式、数据结构 |
| 开发文档 | [docs/dev-spec/career-platform-dev-spec.html](docs/dev-spec/career-platform-dev-spec.html) | 需求对照、架构、ER、Prompt、排期、风险（浏览器打开） |
| 初版评估报告 | [docs/assessment/ai-career-platform-assessment.html](docs/assessment/ai-career-platform-assessment.html) | 最初的工程量评估与方案取舍（浏览器打开） |
