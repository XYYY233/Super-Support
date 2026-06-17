from __future__ import annotations

from sqlalchemy import JSON, Boolean, Column, DateTime, Float, Integer, String, Text, func

from app.db.session import Base


class AppReviewRecord(Base):
    __tablename__ = "app_review_records"

    review_id = Column(String(64), primary_key=True, index=True)
    source = Column(String(32), nullable=False, default="app_review", index=True)
    source_label = Column(String(32), nullable=False, default="评论")
    user_name = Column(String(128), nullable=False, default="匿名用户")
    user_id = Column(String(128), nullable=False, default="")
    user_level = Column(String(64), nullable=False, default="普通用户")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    display_status = Column(String(32), nullable=False, default="待处理", index=True)
    title = Column(String(256), nullable=False, default="")
    content = Column(Text, nullable=False, default="")
    raw_content = Column(Text, nullable=False, default="")
    cleaned_content = Column(Text, nullable=False, default="")
    score = Column(Integer, nullable=False, default=3, index=True)
    summary = Column(Text, nullable=False, default="")
    category = Column(String(64), nullable=False, index=True, default="无意义/闲聊")
    priority = Column(String(8), nullable=False, index=True, default="P2")
    sentiment = Column(String(16), nullable=False, index=True, default="中性")
    status = Column(String(32), nullable=False, default="needs_review", index=True)
    suggestion = Column(Text, nullable=False, default="")
    reply_suggestion = Column(Text, nullable=False, default="")
    reply_draft = Column(Text, nullable=False, default="")
    needs_human_review = Column(Boolean, nullable=False, default=True, index=True)
    reason = Column(Text, nullable=False, default="")
    extra_data = Column(JSON, nullable=False, default=dict)


class ReviewCategory(Base):
    __tablename__ = "review_categories"

    name = Column(String(64), primary_key=True)
    description = Column(Text, nullable=False, default="")
    enabled = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)


class ImportTask(Base):
    __tablename__ = "import_tasks"

    task_id = Column(String(64), primary_key=True)
    filename = Column(String(256), nullable=False, default="")
    status = Column(String(32), nullable=False, default="pending", index=True)
    progress = Column(Float, nullable=False, default=0.0)
    total_rows = Column(Integer, nullable=False, default=0)
    processed_rows = Column(Integer, nullable=False, default=0)
    failed_rows = Column(Integer, nullable=False, default=0)
    message = Column(Text, nullable=False, default="")
    result_total = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    raw_payload = Column(JSON, nullable=False, default=dict)


class ReviewProcessingRecord(Base):
    __tablename__ = "review_processing_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    review_id = Column(String(64), nullable=False, index=True)
    action = Column(String(32), nullable=False, default="reply")
    operator = Column(String(64), nullable=False, default="人工处理")
    note = Column(Text, nullable=False, default="")
    reply_content = Column(Text, nullable=False, default="")
    from_status = Column(String(32), nullable=False, default="")
    to_status = Column(String(32), nullable=False, default="")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)
