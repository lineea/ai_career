# 服务器与部署说明

> 适用项目：AI 职业发展平台（`career-platform`）
> 最后更新：2026-12-21

---

## 1. 服务器信息

| 项 | 值 |
|---|---|
| 云厂商 | 腾讯云 · 轻量应用服务器 |
| 公网 IP | `115.159.95.61` |
| 规格 | 2 核 CPU / 2 GB 内存 / 50 GB SSD / 4 Mbps（300 GB/月） |
| 系统 | Ubuntu 24.04.4 LTS（内核 6.8.0） |
| 磁盘占用 | 约 11 GB / 50 GB |
| Swap | 1.9 GB（`/swap.img`，已启用） |
| 对外地址 | **http://115.159.95.61:8080** （无域名、无 HTTPS） |
| 接口文档 | http://115.159.95.61:8080/api/docs （Swagger UI） |
| 健康检查 | http://115.159.95.61:8080/api/health |

---

## 2. 登录方式

| 项 | 值 |
|---|---|
| 用户名 | `ubuntu`（**不是 root**；root 不可直接登录，需要 `sudo`） |
| 端口 | `22` |
| 认证方式 | SSH 私钥 `whj.pem`（RSA 2048，已绑定实例）；**密码登录已关闭** |
| 私钥位置 | `C:\Users\30798\Documents\Trae-CN\temp_20261217_01\.ssh\whj.pem` |

### 登录命令（Windows PowerShell / CMD 通用）

```powershell
ssh -i "C:\Users\30798\Documents\Trae-CN\temp_20261217_01\.ssh\whj.pem" ubuntu@115.159.95.61
```

首次连接会问 `Are you sure you want to continue connecting (yes/no)?`，输入 `yes` 回车即可。

### 私钥权限问题

若提示 `UNPROTECTED PRIVATE KEY FILE` / `permissions are too open`：

```powershell
# Windows：只保留当前用户读权限
icacls "C:\Users\30798\Documents\Trae-CN\temp_20261217_01\.ssh\whj.pem" /inheritance:r /grant:r "$($env:USERNAME):R"
```

```bash
# Linux / macOS
chmod 600 whj.pem
```

### 换电脑 / 队友要登录 / 私钥丢失

- **方式 A（推荐）**：腾讯云控制台 → 轻量应用服务器 → 点进实例 → 「密钥」页签 → 绑定密钥对（需先关机，再开机生效）。
- **方式 B（网页 VNC）**：控制台 → 实例 → 「登录」（忘记密码可先「重置密码」）→ 在终端里追加自己的公钥：

```bash
mkdir -p ~/.ssh && chmod 700 ~/.ssh
echo 'ssh-ed25519 AAAA...你的公钥' >> ~/.ssh/authorized_keys
chmod 600 ~/.ssh/authorized_keys
```

- **方式 C**：在控制台重置实例密码后，用 `ssh ubuntu@115.159.95.61` 密码登录（当前实例密码登录是关的，重置后即开启，用完建议关回）。

> ⚠️ 安全提示：`whj.pem` 私钥和 DeepSeek API Key 都曾在聊天记录中明文出现过。交接完成后建议到 DeepSeek 控制台**重置 API Key**，并在腾讯云控制台**更换密钥对**。不要把 `whj.pem`、`app.env` 提交到 Git 或发到公开群。

---

## 3. 服务器上装了什么

### 3.1 目录布局（`/opt/career`，属主 `career`）

```
/opt/career/
├── app/        后端代码（main.py、models.py、schemas.py、schema.sql、.env、ai/、core/、routers/、services/、seed/）
├── venv/       Python 3.12 虚拟环境（含全部依赖）
├── frontend/   前端构建产物（dist 拷过来，约 244 KB）
├── data/       app.db（SQLite，WAL 模式，含 app.db-wal / app.db-shm）
├── deploy/     career.service、nginx-career.conf 的服务器侧副本
├── exports/    批量导出 ZIP 临时目录（产物保留 1 小时自动清理）
├── backup/     预留备份目录（目前为空）
└── uploads/    预留上传目录
```

### 3.2 系统级文件

| 文件 | 说明 |
|---|---|
| `/etc/systemd/system/career.service` | 后端服务单元（与仓库 `deploy/career.service` 一致） |
| `/etc/nginx/sites-available/career` → `sites-enabled/career` | Nginx 站点配置（与仓库 `deploy/nginx-career.conf` 一致） |
| `/etc/nginx/nginx.conf` | 全局配置，`gzip on;` 已在这里开启（站点配置里不要再写） |

### 3.3 软件版本

| 组件 | 版本 |
|---|---|
| Python | 3.12.3（`/opt/career/venv/bin/python`） |
| Nginx | 1.24.0 |
| FastAPI / Uvicorn | 0.168.2 / 0.58.0 |
| SQLModel / Pydantic | 0.0.51 / 2.14.4 |
| OpenAI SDK | 3.72.0 |
| bcrypt | 5.1.0 |
| WeasyPrint | 70.0（apt 依赖：libpango、libpangocairo、libcairo2、libgdk-pixbuf-2.0-0、libffi-dev） |
| pypdf | 7.4.1 |
| 中文字体 | fonts-noto-cjk（`Noto Sans CJK SC`、`Noto Serif CJK SC`） |

### 3.4 进程与端口

| 组件 | 监听 | 说明 |
|---|---|---|
| Nginx | `0.0.0.0:8080` | 静态文件 + `/api/` 反代到 `127.0.0.1:8001` |
| uvicorn（`career.service`） | `127.0.0.1:8001` | 单 worker，`User=career`，`MemoryMax=800M`，开机自启 |
| 其他服务（`whale` 等） | `443` | **不是本项目，不要动** |

- 内存实测：uvicorn 常驻约 50 MB；WeasyPrint 渲染时单份峰值约 150 MB（所以批量导出是串行的，一次最多 20 人）。
- **防火墙**：`ufw` 故意保持 `inactive`。因为开启默认 deny 会拦掉 443 上别的服务。端口放行由腾讯云**安全组**负责：TCP 22（SSH）、TCP 8080（站点）已放行，其余保持原样。

---

## 4. 常用运维命令

```bash
# 服务状态 / 重启
sudo systemctl status career --no-pager
sudo systemctl restart career
sudo journalctl -u career -n 100 --no-pager      # 最近 100 行日志
sudo journalctl -u career -f                     # 跟踪日志

# 健康检查
curl -s http://127.0.0.1:8001/api/health         # 直连后端
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8080/   # 经 Nginx 访问前端

# Nginx
sudo nginx -t && sudo systemctl reload nginx

# 资源
free -m
df -h /

# 数据库
sudo -u career sqlite3 /opt/career/data/app.db ".tables"
sudo -u career sqlite3 /opt/career/data/app.db "SELECT count(*) FROM users;"
```

---

## 5. 更新部署

### 5.1 后端更新

```powershell
$k  = "C:\Users\30798\Documents\Trae-CN\temp_20261217_01\.ssh\whj.pem"
$src = "C:\Users\30798\Documents\Trae-CN\temp_20261217_01\career-platform\backend"

ssh -i $k ubuntu@115.159.95.61 "rm -rf /tmp/cu_new && mkdir -p /tmp/cu_new"
scp -i $k -r "$src\." ubuntu@115.159.95.61:/tmp/cu_new/

ssh -i $k ubuntu@115.159.95.61 "sudo cp -r /tmp/cu_new/. /opt/career/app/; sudo chown -R career:career /opt/career/app; sudo chmod 600 /opt/career/app/.env; sudo systemctl restart career; sleep 2; curl -s http://127.0.0.1:8001/api/health"
```

- 本地 `backend/` 里**没有** `.env`（只有 `.env.example`），所以 scp 不会覆盖服务器上的 `.env`，安全。
- 新增 Python 依赖时，**必须用清华镜像**（默认 PyPI 在这台机器上会卡住）：

```bash
sudo -u career /opt/career/venv/bin/pip install -i https://pypi.tuna.tsinghua.edu.cn/simple <包名>
```

### 5.2 前端更新

**不要在服务器上构建**（2 GB 内存跑 Vite 构建会被 OOM 杀掉）。本地构建后只传 `dist`：

```powershell
cd C:\Users\30798\Documents\Trae-CN\temp_20261217_01\career-platform\frontend
npm run build

$k = "C:\Users\30798\Documents\Trae-CN\temp_20261217_01\.ssh\whj.pem"
ssh -i $k ubuntu@115.159.95.61 "rm -rf /tmp/dist_new && mkdir -p /tmp/dist_new"
scp -i $k -r ".\dist\." ubuntu@115.159.95.61:/tmp/dist_new/

ssh -i $k ubuntu@115.159.95.61 "sudo rm -rf /opt/career/frontend/*; sudo cp -r /tmp/dist_new/. /opt/career/frontend/; sudo chown -R career:career /opt/career/frontend; sudo find /opt/career/frontend -type d -exec chmod 755 {} +; sudo find /opt/career/frontend -type f -exec chmod 644 {} +"
```

静态文件直接生效，不需要重启 Nginx。

### 5.3 数据库结构变更

`schema.sql` 里全是 `IF NOT EXISTS`，只会建新表，**不会改已有表**。给已有库加字段/改约束要手工迁移。示例（给 `users.role` 的 CHECK 增加 `alumni`）：

```bash
# 1) 先备份
sudo -u career sqlite3 /opt/career/data/app.db ".backup '/opt/career/backup/app-$(date +%F).db'"

# 2) 停服务 → 迁移 → 起服务（迁移 SQL 见 backend/schema.sql 的 users 定义）
sudo systemctl stop career
sudo -u career sqlite3 /opt/career/data/app.db < migrate.sql
sudo systemctl start career
```

---

## 6. 环境变量（`/opt/career/app/.env`，权限 600，属主 `career`）

| 变量 | 当前值 | 说明 |
|---|---|---|
| `SECRET_KEY` | 随机长串（勿泄露） | JWT 签名密钥；修改后所有已登录用户需重新登录 |
| `LLM_API_KEY` | DeepSeek Key（勿泄露） | 大模型 API Key |
| `LLM_BASE_URL` | `https://api.deepseek.com` | OpenAI 兼容接口地址 |
| `LLM_MODEL` | `deepseek-flash` | 该账号下可用：`deepseek-flash`、`deepseek-v4-pro` |
| `AI_MODE` | `live` | `live` = 调真实模型；`mock` = 返回预置样例（断网/余额不足时兜底） |

- 本地留了一份备份：`C:\Users\30798\Documents\Trae-CN\temp_20261217_01\.ssh\app.env`（含密钥，**不要提交 Git**）。
- 新环境配置模板：`backend/.env.example`。

### 临时切到 mock（演示兜底，30 秒恢复）

```bash
sudo sed -i 's/^AI_MODE=.*/AI_MODE=mock/' /opt/career/app/.env
sudo systemctl restart career
curl -s http://127.0.0.1:8001/api/health        # ai_mode 应显示 mock
```

切回：把 `mock` 换回 `live` 再重启即可。

---

## 7. 数据库

- 路径：`/opt/career/data/app.db`（SQLite，WAL 模式，`busy_timeout=15s`，开启外键）
- 表（11 张 + `sqlite_sequence`）：`users`、`skills`、`student_skills`、`jobs`、`job_skills`、`experiences`、`resumes`、`interviews`、`interview_turns`、`interview_reports`、`audit_logs`
- 当前数据（2026-12-21）：3 用户 / 20 岗位 / 50 技能 / 16 条岗位技能 / 2 份简历 / 3 场面试 / 66 条审计日志

### 演示账号

| 邮箱 | 密码 | 角色 | 姓名 |
|---|---|---|---|
| `teacher@demo.local` | `teacher123` | 教师 | 张老师 |
| `student@demo.local` | `student123` | 学生 | 李同学（人工智能，大三） |
| `wang@demo.local` | `student123` | 学生 | 王同学（软件工程，大四） |

### 种子数据

- `backend/seed/skills.json`（50 条技能，含别名）
- `backend/seed/jobs.json`（20 条 JD，由 DeepSeek 生成）
- 重建种子（幂等，可重复执行）：

```bash
# 在 /opt/career/app 目录、用 career 用户和 venv 执行
cd /opt/career/app && sudo -u career /opt/career/venv/bin/python seed/seed.py
```

### 备份与恢复

```bash
# 备份（在线安全，WAL 下也能用）
sudo -u career sqlite3 /opt/career/data/app.db ".backup '/opt/career/backup/app-$(date +%F).db'"

# 恢复
sudo systemctl stop career
sudo cp /opt/career/backup/app-2026-12-21.db /opt/career/data/app.db
sudo rm -f /opt/career/data/app.db-wal /opt/career/data/app.db-shm
sudo chown career:career /opt/career/data/app.db
sudo systemctl start career
```

### 导出使用记录

教师登录后，在「岗位管理」右上角点「导出使用记录 CSV」，或直接调：

```bash
curl -H "Authorization: Bearer <教师token>" "http://115.159.95.61:8080/api/audit-logs?limit=5000" -o audit_logs.csv
```

---

## 8. 踩过的坑（避免重复）

1. **默认 PyPI 源会卡死** → 统一用 `-i https://pypi.tuna.tsinghua.edu.cn/simple`。
2. **Nginx 站点配置里写 `gzip on;` 会报 duplicate**（全局 `nginx.conf` 已开），已从站点配置删掉。
3. **不要在服务器上构建前端**，2 GB 内存会 OOM；本地 `npm run build`，只传 `dist`。
4. **`ufw` 不要开启**，否则默认 deny 会拦掉 443 上的其他服务；端口由云安全组管理。
5. **8080 要同时放行云安全组**（ufw 之外的第二道），否则外网连不上。
6. **SQLite 的 CHECK 约束改不了**，加新角色/新枚举值要重建表迁移（见 5.3）。
7. **WeasyPrint 需要系统库和中文字体**，缺字体导出 PDF 是方块/空白；重装系统时按 3.3 节装全。
8. **批量导出要串行**：WeasyPrint 单份峰值约 150 MB，并发会 OOM；代码里已限制一次最多 20 人、保留 1 小时。
9. **AI 接口超时**：Nginx `proxy_read_timeout 180s` 已配置；面试单轮响应 0.7–2.5 s，JD 解析 1.5–8 s，均正常。
