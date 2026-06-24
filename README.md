# 🏦 智能银行理财顾问系统

基于 RAG 和 Agent 技术的智能银行理财顾问系统，提供基金/理财产品查询、智能投顾、持仓管理、数据可视化等服务。

## 技术栈

| 层级 | 技术 |
|------|------|
| 前端 | Vue3 + Vite + Element Plus + ECharts + Axios + Pinia |
| 后端 | Python + FastAPI + SQLAlchemy + ChromaDB |
| 数据库 | MySQL 8.4 + Redis |
| AI | RAG 产品检索 + Agent 投顾分析 |

## 项目结构

```
├── frontend/          # Vue3 前端
│   └── src/
│       ├── views/     # 页面组件（auth/home/advisor/products/portfolio/news/dashboard/admin）
│       ├── components/# 公共组件
│       ├── router/    # 路由配置 + 守卫
│       ├── stores/    # Pinia 状态管理
│       └── api/       # API 封装
├── backend/           # FastAPI 后端
│   └── app/
│       ├── models/    # 8 张数据表模型
│       ├── schemas/   # Pydantic 请求/响应模型
│       ├── api/v1/    # API 路由
│       ├── services/  # 业务逻辑
│       └── middleware/ # 认证/权限中间件
└── docs/              # 设计文档
```

## 快速启动

### 1. 数据库

确保 MySQL 8.4 已启动，执行建库：

```sql
CREATE DATABASE IF NOT EXISTS fin_advisor CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

数据库连接配置在 `backend/app/config.py`（默认 root/877011@localhost:3306/fin_advisor）。

### 2. 后端

```bash
cd backend
pip install -r requirements.txt
python -m uvicorn app.main:app --host 0.0.0.0 --port 8080 --reload
```

API 文档：http://localhost:8080/docs

### 3. 前端

```bash
cd frontend
npm install
npm run dev
```

前端页面：http://localhost:5173（Vite 代理自动转发 `/api` 到后端 8080 端口）

### 4. 默认管理员账号

| 用户名 | 密码 |
|--------|------|
| admin | admin123456 |

## 开发阶段

| 阶段 | 状态 | 内容 |
|------|:----:|------|
| 第一阶段 | ✅ 完成 | 项目脚手架、数据库、用户认证、角色权限 |
| 第二阶段 | ⬜ 待开发 | 金融产品知识库（基金/理财产品CRUD、语义搜索） |
| 第三阶段 | ⬜ 待开发 | 智能投顾助手（风险测评、Agent分析、RAG匹配） |
| 第四阶段 | ⬜ 待开发 | 用户资产管理（持仓、交易、收益计算） |
| 第五阶段 | ⬜ 待开发 | 市场资讯与投资者教育 |
| 第六阶段 | ⬜ 待开发 | 数据可视化看板、部署 |

## 当前进度（第一阶段交付物）

- ✅ MySQL 数据库 fin_advisor，8 张表已建
- ✅ 后端 FastAPI 脚手架，用户注册/登录/JWT认证/角色权限
- ✅ 前端 Vue3 + Element Plus + 路由守卫
- ✅ 登录/注册页面 + 主布局（侧边栏+顶栏+内容区）
- ✅ admin 管理员账号（角色 admin）
- ✅ 前后端联调通过
