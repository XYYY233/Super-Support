from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

from app.core.categories import APP_REVIEW_CATEGORY_NAMES


ReviewSource = Literal["app_review"]
ReviewStatus = Literal["raw", "cleaned", "classified", "needs_review", "confirmed"]
ReviewSentiment = Literal["正向", "中性", "负向"]
ReviewPriority = Literal["P0", "P1", "P2", "P3"]
ImportTaskStatus = Literal["pending", "processing", "completed", "failed", "canceling", "canceled"]


class ReviewInput(BaseModel):
    review_id: str
    content: str
    score: int = Field(ge=1, le=5)


class ReviewCleaned(BaseModel):
    review_id: str
    raw_content: str
    cleaned_content: str
    content_length: int
    is_noise: bool
    noise_reason: str | None = None


class ReviewClassification(BaseModel):
    review_id: str
    category: str = Field(default="无意义/闲聊")
    sentiment: ReviewSentiment = "中性"
    priority: ReviewPriority = "P2"
    summary: str = ""
    reply_suggestion: str = ""
    reason: str = ""
    needs_human_review: bool = True
    extra_data: dict[str, Any] = Field(default_factory=dict)

    @classmethod
    def ensure_category(cls, category: str) -> str:
        return category if category in APP_REVIEW_CATEGORY_NAMES else "无意义/闲聊"


class ReviewProcessed(BaseModel):
    review_id: str
    raw_content: str
    cleaned_content: str
    score: int
    category: str
    sentiment: ReviewSentiment
    priority: ReviewPriority
    summary: str
    reply_suggestion: str
    is_noise: bool
    noise_reason: str | None = None
    needs_human_review: bool
    reason: str = ""
    extra_data: dict[str, Any] = Field(default_factory=dict)
    processing_records: list[dict[str, Any]] = Field(default_factory=list)


class ReviewProcessingRecordOut(BaseModel):
    id: int
    review_id: str
    action: str
    operator: str
    note: str
    reply_content: str
    from_status: str
    to_status: str
    created_at: str


class ReviewBatchResult(BaseModel):
    total: int
    processed: int
    noise_count: int
    category_counts: dict[str, int]
    items: list[ReviewProcessed]


class CategoryOption(BaseModel):
    name: str
    description: str


class ImportTaskOut(BaseModel):
    task_id: str
    filename: str
    status: ImportTaskStatus
    progress: float
    total_rows: int
    processed_rows: int
    failed_rows: int
    message: str = ""
    cancel_requested: bool = False
