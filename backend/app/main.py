from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import inspect, text

from app.api.routes import router
from app.db.session import Base, engine
from app import models  # noqa: F401


def create_app() -> FastAPI:
    app = FastAPI(title="Support AI Workbench API", version="0.1.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(router, prefix="/api")

    @app.on_event("startup")
    def _create_tables() -> None:
        Base.metadata.create_all(bind=engine)
        _drop_legacy_columns()

    return app


def _drop_legacy_columns() -> None:
    inspector = inspect(engine)
    if "app_review_records" not in inspector.get_table_names():
        return

    columns = {column["name"] for column in inspector.get_columns("app_review_records")}
    legacy_columns = []
    if "cluster" in columns:
        legacy_columns.append("cluster")
    if "confidence" in columns:
        legacy_columns.append("confidence")
    if not legacy_columns:
        return

    with engine.begin() as connection:
        for column_name in legacy_columns:
            connection.execute(text(f"ALTER TABLE app_review_records DROP COLUMN IF EXISTS {column_name}"))


app = create_app()
