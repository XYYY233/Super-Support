# SuperSupport

客服工单与用户评论反馈的人工协作工作台。

## 目录结构

- `frontend/`: Next.js 前端工作台
- `backend/`: FastAPI 后端服务
- `docs/prd/`: 产品需求文档

## 数据库启动

```powershell
cd E:\SuperSupport
docker compose up -d postgres
```

数据库会在 `localhost:5433` 暴露服务，后端直接连接这个地址即可。

## 后端运行

```powershell
cd E:\SuperSupport\backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --reload --port 8000
```

健康检查：

```text
http://localhost:8000/api/healthz
```

## 完整启动流程

1. 启动 PostgreSQL：
   ```powershell
   cd E:\SuperSupport
   docker compose up -d postgres
   ```
2. 准备后端环境：
   ```powershell
   cd E:\SuperSupport\backend
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   copy .env.example .env
   ```
3. 启动后端：
   ```powershell
   uvicorn app.main:app --reload --port 8000
   ```
4. 验证服务：
   - 数据库：`docker compose ps`
   - 后端：`http://localhost:8000/api/healthz`

## 当前状态

- 前端已拆到 `frontend/`
- 后端已搭好 `FastAPI + PostgreSQL` 骨架
- 当前 API 还是占位实现，后续接入数据库和 OpenAI 业务逻辑
