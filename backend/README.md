# Backend

FastAPI backend for the support workbench.

## What it does

- Import and process app review / feedback data
- Clean noisy text before classification
- Call Qwen through the OpenAI-compatible DashScope API
- Store processed review records in PostgreSQL

## Local setup

```powershell
cd ..\..
docker compose up -d postgres

cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --reload --port 8000
```

Wait until PostgreSQL is healthy before starting the backend:

```powershell
docker compose ps
```

The Docker PostgreSQL service listens on `localhost:5433` to avoid conflicts with any local PostgreSQL server already running on `5432`.

To reset the local database data:

```powershell
docker compose down -v
```

## Environment variables for Qwen / DashScope

Set these in your shell or in the `.env` file copied from `.env.example`:

```powershell
$env:DASHSCOPE_API_KEY="sk-xxx"
$env:DASHSCOPE_WORKSPACE_ID="your-workspace-id"
$env:QWEN_MODEL="qwen3.7-plus"
```

If you already have the complete compatible-mode base URL, you can set it directly:

```powershell
$env:DASHSCOPE_API_KEY="sk-xxx"
$env:DASHSCOPE_BASE_URL="https://{WorkspaceId}.cn-beijing.maas.aliyuncs.com/compatible-mode/v1"
$env:QWEN_MODEL="qwen3.7-plus"
```

Notes:

- `DASHSCOPE_API_KEY` is the API key for DashScope / Bailei
- `DASHSCOPE_WORKSPACE_ID` is used to build the compatible-mode base URL automatically
- Do not commit the real API key to the repository

## Key folders

- `app/api/`: API routes
- `app/core/`: configuration and category definitions
- `app/db/`: database connection
- `app/models/`: SQLAlchemy models
- `app/schemas/`: Pydantic schemas
- `app/services/`: AI and business logic
