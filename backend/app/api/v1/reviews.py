from __future__ import annotations

import csv
import io
import json
from typing import Any, Iterable

from fastapi import APIRouter, File, HTTPException, Query, UploadFile
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.core.config import get_settings
from app.schemas.review import CategoryOption, ImportTaskOut, ReviewBatchResult, ReviewInput, ReviewProcessed
from app.services.review_pipeline import ReviewPipeline
from app.services.review_store import (
    create_import_task,
    delete_category,
    request_import_cancel,
    set_reply_processed,
    get_import_task,
    get_record,
    get_summary,
    iter_import_task_events,
    list_categories,
    list_records,
    start_import_task,
    update_record,
    upsert_category,
)

router = APIRouter()
pipeline = ReviewPipeline()
settings = get_settings()


class CategoryCreate(BaseModel):
    name: str = Field(min_length=1)
    description: str = Field(default="")


class CategoryUpdate(BaseModel):
    description: str = Field(default="")


class ReviewUpdatePayload(BaseModel):
    displayStatus: str | None = None
    category: str | None = None
    priority: str | None = None
    replyDraft: str | None = None
    replySuggestion: str | None = None
    needsHumanReview: bool | None = None


class ReviewReplyPayload(BaseModel):
    replyContent: str = Field(default="")
    operator: str = Field(default="人工处理")


@router.get("/categories", response_model=list[CategoryOption])
def get_categories() -> list[CategoryOption]:
    return [CategoryOption(**item) for item in list_categories()]


@router.post("/categories", response_model=list[CategoryOption])
def create_category(payload: CategoryCreate) -> list[CategoryOption]:
    categories = upsert_category(payload.name, payload.description)
    return [CategoryOption(**item) for item in categories]


@router.patch("/categories/{name}", response_model=list[CategoryOption])
def patch_category(name: str, payload: CategoryUpdate) -> list[CategoryOption]:
    categories = upsert_category(name, payload.description)
    return [CategoryOption(**item) for item in categories]


@router.delete("/categories/{name}", response_model=list[CategoryOption])
def remove_category(name: str) -> list[CategoryOption]:
    categories = delete_category(name)
    return [CategoryOption(**item) for item in categories]


@router.get("/summary")
def dashboard_summary() -> dict[str, Any]:
    return get_summary()


@router.get("/records")
def list_review_records(
    category: str | None = Query(default=None),
    status: str | None = Query(default=None),
    priority: str | None = Query(default=None),
    query: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    limit: int | None = Query(default=None, ge=1, le=200),
) -> dict[str, Any]:
    effective_page_size = limit if limit is not None else page_size
    result = list_records(
        filters={
            "category": category,
            "status": status,
            "priority": priority,
            "query": query,
        },
        offset=(page - 1) * effective_page_size,
        limit=effective_page_size,
    )
    return {"items": result["items"], "total": result["total"], "page": page, "page_size": effective_page_size}


@router.get("/records/{record_id}")
def get_review_record(record_id: str) -> dict[str, Any]:
    record = get_record(record_id)
    if not record:
        raise HTTPException(status_code=404, detail="Record not found")
    return record


@router.patch("/records/{record_id}")
def patch_review_record(record_id: str, payload: ReviewUpdatePayload) -> dict[str, Any]:
    patch = payload.model_dump(exclude_none=True)
    updated = update_record(record_id, patch)
    if not updated:
        raise HTTPException(status_code=404, detail="Record not found")
    return updated


@router.post("/records/{record_id}/reply")
def reply_review_record(record_id: str, payload: ReviewReplyPayload) -> dict[str, Any]:
    updated = set_reply_processed(record_id, payload.replyContent, payload.operator)
    if not updated:
        raise HTTPException(status_code=404, detail="Record not found")
    return updated


@router.get("/import/{task_id}", response_model=ImportTaskOut)
def get_import_status(task_id: str) -> ImportTaskOut:
    task = get_import_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return ImportTaskOut(**task)


@router.post("/import/{task_id}/cancel", response_model=ImportTaskOut)
def cancel_import(task_id: str) -> ImportTaskOut:
    task = request_import_cancel(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return ImportTaskOut(**task)


@router.get("/import/{task_id}/events")
def stream_import_events(task_id: str):
    def event_stream() -> Iterable[str]:
        for payload in iter_import_task_events(task_id):
            yield f"event: {payload['event']}\n"
            yield f"data: {json.dumps(payload['data'], ensure_ascii=False)}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@router.post("/import", response_model=ImportTaskOut)
async def import_reviews(file: UploadFile = File(...)) -> ImportTaskOut:
    raw_bytes = await file.read()
    filename = file.filename or "import.csv"
    task = create_import_task(filename, {"filename": filename})
    start_import_task(task_id=task["task_id"], raw_bytes=raw_bytes)
    return ImportTaskOut(**task)


@router.post("/classify", response_model=ReviewProcessed)
def classify_review(payload: ReviewInput) -> ReviewProcessed:
    return pipeline.process_one(payload)


@router.post("/import-text", response_model=ReviewProcessed)
def classify_text(review: ReviewInput) -> ReviewProcessed:
    return pipeline.process_one(review)
