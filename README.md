# 基于 WebSocket+JWT 的实时聊天室系统

网络空间安全专业课程设计项目，实现了一个带安全增强的实时聊天室系统。

## 功能特性

- **用户系统**：注册、登录、JWT 身份认证
- **实时聊天**：公聊广播、私聊、群聊
- **在线状态**：实时显示在线用户
- **消息搜索**：按发送者、关键词、日期范围检索
- **群组管理**：创建群组、加入群组、群组消息
- **离线消息**：用户离线时私信暂存，上线后推送

## 安全增强

| 措施 | 说明 |
|---|---|
| JWT 无状态鉴权 | HS256 签名，24 小时过期，SECRET_KEY 环境变量注入 |
| bcrypt 密码哈希 | 加盐存储，防彩虹表 |
| 密码强度校验 | 8 位以上，含大小写字母、数字、特殊字符 |
| REST 限流 | 20 次/分钟/IP，防暴力破解 |
| WebSocket 限流 | 20 条/秒/用户 |
| XSS 防护 | 消息内容 HTML 标签剥离 |
| CSP 安全头 | Content-Security-Policy、X-Frame-Options 等 |
| CORS 白名单 | 限制跨域来源 |

## 技术栈

- **后端**：Python / FastAPI / Uvicorn
- **实时通信**：WebSocket
- **数据库**：SQLite (aiosqlite)
- **认证**：JWT (python-jose) + bcrypt
- **前端**：原生 HTML / CSS / JavaScript（单页应用）

## 快速开始

```bash
# 克隆仓库
git clone https://github.com/42-y/chatroom-system.git
cd chatroom-system

# 安装依赖
pip install -r requirements.txt

# 启动服务
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

浏览器打开 `http://localhost:8000`。

> 可选：复制 `.env.example` 为 `.env` 并自定义 `SECRET_KEY` 和 `CORS_ORIGINS`。

### Docker 部署

```bash
# 构建并启动
docker compose up -d

# 查看日志
docker compose logs -f

# 停止
docker compose down
```

## 压力测试

```bash
python stress_test.py
```

测试结果：50 客户端并发，5000 条消息，吞吐量 **342 msg/s**。
