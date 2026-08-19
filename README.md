# 鸭词 Yaci · 多用户版（MVP）

基于原单机版升级：**账号系统 + 云端同步**。用户注册登录后，学习进度自动同步到服务器，换设备登录不丢失。

## 结构

```
ielts-app-server/
├── server.py          # FastAPI 后端（注册/登录/状态同步 API）
├── static/index.html  # 前端（单文件，含全部 UI + 词库）
├── requirements.txt   # Python 依赖
├── Dockerfile         # 容器化部署
└── data.db            # SQLite 数据库（运行后自动生成，含用户与学习状态）
```

## 本地运行

```bash
pip install -r requirements.txt
uvicorn server:app --host 0.0.0.0 --port 8000
# 浏览器打开 http://localhost:8000/
```

## API 一览

| 方法   | 路径            | 说明                                    |
| ---- | ------------- | ------------------------------------- |
| POST | /api/register | 注册 `{username, password}` → `{token}` |
| POST | /api/login    | 登录 → `{token}`                        |
| GET  | /api/state    | 拉取当前用户全部学习状态（Bearer token 认证）         |
| PUT  | /api/state    | 上传/覆盖学习状态                             |

前端策略：**本地优先 + 自动云端备份**——所有操作即时写入 localStorage，防抖 0.8 秒后全量推送云端；登录时若云端有数据则自动恢复。

## 部署到公网（免费/低成本方案）

### 方案 A：Railway（推荐，最简单）

1. 注册 <https://railway.app（可用> GitHub 登录）
2. New Project → Deploy from local / 连接 GitHub 仓库
3. Railway 自动识别 Dockerfile，一键部署，自动分配公网域名（*.up.railway.app）
4. 免费额度每月 $5，本项目内存占用极低，够几千用户测试

### 方案 B：Render

1. 注册 <https://render.com>
2. New → Web Service → 上传本项目
3. Build: `pip install -r requirements.txt`；Start: `uvicorn server:app --host 0.0.0.0 --port $PORT`
4. 免费层（会休眠，冷启动约 30 秒）

### 方案 C：国内服务器（正式商用必须）

1. 买一台轻量云服务器（腾讯云/阿里云，约 ¥50-100/月）
2. 域名 + **ICP 备案**（约 2-4 周）
3. `docker build -t ielts . && docker run -d -p 80:8000 -v $(pwd)/data:/app/data ielts`
4. 配 HTTPS（Caddy 或 nginx + certbot）

## ⚠️ 商用前必须解决

1. **词库版权**：当前词库来自网络流传的雅思词汇 Excel，商用需替换为自有内容或取得授权
2. **安全升级**：演示版用 sha256 哈希 + 静态 token，正式版应换 bcrypt + JWT + HTTPS
3. **合规**：国内正式运营需 ICP 备案；接入收费需营业执照 + 微信/支付宝商户号
4. **备份**：SQLite 单文件，记得定时备份 data.db；用户量大了换 PostgreSQL

