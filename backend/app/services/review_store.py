from __future__ import annotations

import csv
import io
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from typing import Any, Iterable, Iterator

from sqlalchemy import func, select

from app.core.categories import APP_REVIEW_CATEGORIES
from app.db.session import SessionLocal
from app.models.ticket import AppReviewRecord, ImportTask, ReviewCategory, ReviewProcessingRecord
from app.schemas.review import ReviewInput
from app.services.review_pipeline import ReviewPipeline

_PIPELINE = ReviewPipeline()
_LOCK = threading.Lock()
_IMPORT_BATCH_SIZE = 25
_IMPORT_PARALLELISM = 4


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _now_text(value: datetime | None = None) -> str:
    current = value or _now()
    return current.astimezone().strftime("%Y-%m-%d %H:%M")


def _seed_categories_if_needed() -> None:
    with SessionLocal() as session:
        existing = session.execute(select(func.count(ReviewCategory.name))).scalar_one()
        if existing:
            return
        for item in APP_REVIEW_CATEGORIES:
            session.add(ReviewCategory(name=item["name"], description=item["description"], enabled=True))
        session.commit()


def _record_to_dict(record: AppReviewRecord) -> dict[str, Any]:
    extra_data = record.extra_data or {}
    return {
        "id": record.review_id,
        "source": record.source,
        "sourceLabel": record.source_label,
        "userName": record.user_name,
        "userId": record.user_id,
        "userLevel": record.user_level,
        "createdAt": _now_text(record.created_at),
        "updatedAt": _now_text(record.updated_at),
        "displayStatus": record.display_status,
        "title": record.title,
        "content": record.content,
        "rawContent": record.raw_content,
        "cleanedContent": record.cleaned_content,
        "summary": record.summary,
        "category": record.category,
        "priority": record.priority,
        "sentiment": record.sentiment,
        "status": record.status,
        "suggestion": record.suggestion,
        "replySuggestion": record.reply_suggestion,
        "needsHumanReview": record.needs_human_review,
        "replyDraft": record.reply_draft,
        "reason": record.reason,
        "extraData": extra_data,
        "summarySource": extra_data.get("summary_source", ""),
        "score": record.score,
    }


def _processing_record_to_dict(record: ReviewProcessingRecord) -> dict[str, Any]:
    return {
        "id": record.id,
        "reviewId": record.review_id,
        "action": record.action,
        "operator": record.operator,
        "note": record.note,
        "replyContent": record.reply_content,
        "fromStatus": record.from_status,
        "toStatus": record.to_status,
        "createdAt": _now_text(record.created_at),
    }


def _category_to_dict(category: ReviewCategory) -> dict[str, Any]:
    return {"name": category.name, "description": category.description}


def list_categories() -> list[dict[str, Any]]:
    _seed_categories_if_needed()
    with SessionLocal() as session:
        categories = session.execute(select(ReviewCategory).order_by(ReviewCategory.name.asc())).scalars().all()
        return [_category_to_dict(item) for item in categories]


def upsert_category(name: str, description: str) -> list[dict[str, Any]]:
    _seed_categories_if_needed()
    with _LOCK, SessionLocal() as session:
        category = session.get(ReviewCategory, name)
        if category:
            category.description = description
        else:
            session.add(ReviewCategory(name=name, description=description, enabled=True))
        session.commit()
    return list_categories()


def delete_category(name: str) -> list[dict[str, Any]]:
    _seed_categories_if_needed()
    with _LOCK, SessionLocal() as session:
        category = session.get(ReviewCategory, name)
        if category:
            session.delete(category)
            session.commit()
    return list_categories()


def get_category_map() -> dict[str, dict[str, Any]]:
    return {item["name"]: item for item in list_categories()}


def list_records(
    *,
    filters: dict[str, Any] | None = None,
    offset: int = 0,
    limit: int | None = None,
) -> dict[str, Any]:
    _seed_categories_if_needed()
    filters = filters or {}
    with SessionLocal() as session:
        query = select(AppReviewRecord)
        if filters.get("category") and filters["category"] != "??":
            query = query.where(AppReviewRecord.category == filters["category"])
        if filters.get("status") and filters["status"] != "??":
            status = filters["status"]
            if status == "???":
                query = query.where(AppReviewRecord.display_status == "???")
            elif status == "???":
                query = query.where(AppReviewRecord.display_status == "???")
        if filters.get("priority") and filters["priority"] != "??":
            query = query.where(AppReviewRecord.priority == filters["priority"])
        if filters.get("query"):
            q = f"%{filters['query']}%"
            query = query.where(
                (AppReviewRecord.title.ilike(q))
                | (AppReviewRecord.content.ilike(q))
                | (AppReviewRecord.user_name.ilike(q))
            )
        total = session.execute(select(func.count()).select_from(query.subquery())).scalar_one()
        query = query.order_by(AppReviewRecord.created_at.desc())
        if offset:
            query = query.offset(offset)
        if limit is not None:
            query = query.limit(limit)
        records = session.execute(query).scalars().all()
        return {"items": [_record_to_dict(item) for item in records], "total": int(total)}


def get_record(record_id: str) -> dict[str, Any] | None:
    _seed_categories_if_needed()
    with SessionLocal() as session:
        record = session.get(AppReviewRecord, record_id)
        if not record:
            return None
        payload = _record_to_dict(record)
        processing_records = session.execute(
            select(ReviewProcessingRecord)
            .where(ReviewProcessingRecord.review_id == record_id)
            .order_by(ReviewProcessingRecord.created_at.asc(), ReviewProcessingRecord.id.asc())
        ).scalars().all()
        payload["processingRecords"] = [_processing_record_to_dict(item) for item in processing_records]
        return payload


def upsert_record_from_processed(
    *,
    review_id: str,
    content: str,
    score: int,
    processed: dict[str, Any],
    display_status: str,
    source_label: str = "评论",
    user_name: str = "匿名用户",
    user_id: str = "",
    user_level: str = "普通用户",
) -> dict[str, Any]:
    _seed_categories_if_needed()
    with _LOCK, SessionLocal() as session:
        return _upsert_record_from_processed_session(
            session=session,
            review_id=review_id,
            content=content,
            score=score,
            processed=processed,
            display_status=display_status,
            source_label=source_label,
            user_name=user_name,
            user_id=user_id,
            user_level=user_level,
        )


def _upsert_record_from_processed_session(
    *,
    session,
    review_id: str,
    content: str,
    score: int,
    processed: dict[str, Any],
    display_status: str,
    source_label: str,
    user_name: str,
    user_id: str,
    user_level: str,
) -> dict[str, Any]:
    record = session.get(AppReviewRecord, review_id) or AppReviewRecord(review_id=review_id)
    title = processed.get("summary") or content[:32] or "未命名反馈"
    record.source = "app_review"
    record.source_label = source_label
    record.user_name = user_name
    record.user_id = user_id
    record.user_level = user_level
    record.display_status = display_status
    record.title = title
    record.content = content
    record.raw_content = processed.get("raw_content") or content
    record.cleaned_content = processed.get("cleaned_content") or content
    record.score = score
    record.summary = processed.get("summary") or ""
    record.category = processed.get("category") or "无意义/闲聊"
    record.priority = processed.get("priority") or "P2"
    record.sentiment = processed.get("sentiment") or "中性"
    record.status = "needs_review" if processed.get("needs_human_review", True) else "confirmed"
    record.suggestion = processed.get("reason") or ""
    record.reply_suggestion = processed.get("reply_suggestion") or ""
    record.reply_draft = processed.get("reply_suggestion") or ""
    record.needs_human_review = bool(processed.get("needs_human_review", True))
    record.reason = processed.get("reason") or ""
    record.extra_data = processed.get("extra_data") or {}
    session.add(record)
    return _record_to_dict(record)


def update_record(record_id: str, patch: dict[str, Any]) -> dict[str, Any] | None:
    _seed_categories_if_needed()
    with _LOCK, SessionLocal() as session:
        record = session.get(AppReviewRecord, record_id)
        if not record:
            return None
        if "displayStatus" in patch:
            record.display_status = patch["displayStatus"]
        if "category" in patch:
            record.category = patch["category"]
        if "priority" in patch:
            record.priority = patch["priority"]
        if "replyDraft" in patch:
            record.reply_draft = patch["replyDraft"]
        if "replySuggestion" in patch:
            record.reply_suggestion = patch["replySuggestion"]
        if "needsHumanReview" in patch:
            record.needs_human_review = patch["needsHumanReview"]
            record.status = "needs_review" if patch["needsHumanReview"] else "confirmed"
        session.commit()
        session.refresh(record)
        return _record_to_dict(record)


def set_reply_processed(record_id: str, reply_content: str, operator: str = "人工处理") -> dict[str, Any] | None:
    _seed_categories_if_needed()
    with _LOCK, SessionLocal() as session:
        record = session.get(AppReviewRecord, record_id)
        if not record:
            return None
        from_status = record.display_status
        record.reply_draft = reply_content
        record.display_status = "已处理"
        record.needs_human_review = False
        record.status = "confirmed"
        session.add(
            ReviewProcessingRecord(
                review_id=record_id,
                action="reply",
                operator=operator,
                note="人工回复并确认处理",
                reply_content=reply_content,
                from_status=from_status,
                to_status="已处理",
            )
        )
        session.commit()
        session.refresh(record)
        return get_record(record_id)


def get_summary() -> dict[str, Any]:
    _seed_categories_if_needed()
    with SessionLocal() as session:
        total = session.execute(select(func.count(AppReviewRecord.review_id))).scalar_one()
        pending_count = session.execute(
            select(func.count(AppReviewRecord.review_id)).where(AppReviewRecord.display_status == "待处理")
        ).scalar_one()
        processed_count = session.execute(
            select(func.count(AppReviewRecord.review_id)).where(AppReviewRecord.display_status == "已处理")
        ).scalar_one()
        high_priority_count = session.execute(
            select(func.count(AppReviewRecord.review_id)).where(AppReviewRecord.priority.in_(["P0", "P1"]))
        ).scalar_one()

        category_counts = dict(
            session.execute(
                select(AppReviewRecord.category, func.count(AppReviewRecord.review_id)).group_by(AppReviewRecord.category)
            ).all()
        )
        status_counts = dict(
            session.execute(
                select(AppReviewRecord.display_status, func.count(AppReviewRecord.review_id)).group_by(
                    AppReviewRecord.display_status
                )
            ).all()
        )
        priority_counts = dict(
            session.execute(
                select(AppReviewRecord.priority, func.count(AppReviewRecord.review_id)).group_by(AppReviewRecord.priority)
            ).all()
        )

    return {
        "total": int(total),
        "pending_count": int(pending_count),
        "processed_count": int(processed_count),
        "high_priority_count": int(high_priority_count),
        "category_counts": category_counts,
        "status_counts": status_counts,
        "priority_counts": priority_counts,
        "recent_trend": [],
    }


def create_import_task(filename: str, raw_payload: dict[str, Any]) -> dict[str, Any]:
    _seed_categories_if_needed()
    task_id = uuid.uuid4().hex[:12]
    with SessionLocal() as session:
        task = ImportTask(
            task_id=task_id,
            filename=filename,
            status="pending",
            progress=0.0,
            total_rows=0,
            processed_rows=0,
            failed_rows=0,
            message="等待开始处理",
            raw_payload={**raw_payload, "cancel_requested": False},
        )
        session.add(task)
        session.commit()
    return get_import_task(task_id)


def get_import_task(task_id: str) -> dict[str, Any] | None:
    with SessionLocal() as session:
        task = session.get(ImportTask, task_id)
        if not task:
            return None
        payload = task.raw_payload or {}
        return {
            "task_id": task.task_id,
            "filename": task.filename,
            "status": task.status,
            "progress": task.progress,
            "total_rows": task.total_rows,
            "processed_rows": task.processed_rows,
            "failed_rows": task.failed_rows,
            "message": task.message,
            "cancel_requested": bool(payload.get("cancel_requested", False)),
        }


def _update_task(task_id: str, **patch: Any) -> dict[str, Any] | None:
    with _LOCK, SessionLocal() as session:
        task = session.get(ImportTask, task_id)
        if not task:
            return None
        for key, value in patch.items():
            setattr(task, key, value)
        session.commit()
        session.refresh(task)
        return get_import_task(task_id)


def _set_task_cancel_requested(task_id: str, cancel_requested: bool) -> dict[str, Any] | None:
    with _LOCK, SessionLocal() as session:
        task = session.get(ImportTask, task_id)
        if not task:
            return None
        payload = dict(task.raw_payload or {})
        payload["cancel_requested"] = cancel_requested
        task.raw_payload = payload
        if cancel_requested and task.status in {"pending", "processing"}:
            task.status = "canceled"
            task.message = "导入已中止"
        session.commit()
        session.refresh(task)
        return get_import_task(task_id)


def request_import_cancel(task_id: str) -> dict[str, Any] | None:
    return _set_task_cancel_requested(task_id, True)


def _is_cancel_requested(task_id: str) -> bool:
    with SessionLocal() as session:
        task = session.get(ImportTask, task_id)
        if not task:
            return True
        payload = task.raw_payload or {}
        return bool(payload.get("cancel_requested", False))


def _iter_csv_rows(raw_bytes: bytes) -> Iterator[dict[str, str]]:
    text = _decode_bytes(raw_bytes)
    stream = io.StringIO(text)
    sample = stream.read(4096)
    stream.seek(0)
    has_header = False
    if sample.strip():
        try:
            has_header = csv.Sniffer().has_header(sample)
        except csv.Error:
            has_header = True

    if has_header:
        reader = csv.DictReader(stream)
        for row in reader:
            if row:
                yield {key.strip(): (value or "").strip() for key, value in row.items() if key}
        return

    reader = csv.reader(stream)
    for index, row in enumerate(reader, start=1):
        if not row:
            continue
        first_value = (row[0] or "").strip()
        second_value = (row[1] or "").strip() if len(row) > 1 else ""
        third_value = (row[2] or "").strip() if len(row) > 2 else ""
        yield {
            "userId": first_value,
            "reviewId": f"row-{index}",
            "content": second_value or third_value or first_value,
            "score": third_value if third_value.isdigit() else "3",
        }


def _decode_bytes(raw_bytes: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-8", "gb18030", "cp1252", "latin-1"):
        try:
            return raw_bytes.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw_bytes.decode("utf-8", errors="ignore")


def _chunked(items: Iterable[dict[str, str]], size: int) -> Iterator[list[dict[str, str]]]:
    batch: list[dict[str, str]] = []
    for item in items:
        batch.append(item)
        if len(batch) >= size:
            yield batch
            batch = []
    if batch:
        yield batch


def _row_to_review_input(task_id: str, index: int, row: dict[str, str]) -> tuple[ReviewInput, str, str, str]:
    source_review_id = row.get("reviewId") or row.get("review_id") or row.get("id") or f"row-{index}"
    review_id = f"{task_id}:{source_review_id}"
    user_id = row.get("userId") or row.get("user_id") or row.get("uid") or ""
    content = row.get("content") or row.get("review") or row.get("text") or row.get("body") or ""
    score_text = row.get("score") or row.get("rating") or row.get("stars") or "3"
    try:
        score = min(max(int(float(score_text)), 1), 5)
    except ValueError:
        score = 3
    return ReviewInput(review_id=review_id, content=content, score=score), review_id, source_review_id, user_id


def _process_review(review: ReviewInput) -> dict[str, Any]:
    processed = _PIPELINE.process_one(review).model_dump()
    processed.setdefault("extra_data", {})
    return processed


def process_import_rows(
    *,
    task_id: str,
    rows: Iterable[dict[str, str]],
    total_rows: int | None = None,
    batch_size: int = _IMPORT_BATCH_SIZE,
) -> dict[str, int]:
    processed = 0
    failed = 0
    seen_rows = 0
    expected_total = total_rows or 0

    for batch_index, batch in enumerate(_chunked(rows, batch_size), start=1):
        if _is_cancel_requested(task_id):
            break

        row_jobs: list[tuple[ReviewInput, str, str, str]] = []
        score_map: dict[str, int] = {}
        for index, row in enumerate(batch, start=(batch_index - 1) * batch_size + 1):
            seen_rows += 1
            review_input, review_id, source_review_id, user_id = _row_to_review_input(task_id, index, row)
            row_jobs.append((review_input, review_id, source_review_id, user_id))
            score_map[review_id] = review_input.score
        if not expected_total:
            expected_total = seen_rows

        results: dict[str, dict[str, Any]] = {}
        max_workers = min(_IMPORT_PARALLELISM, len(row_jobs)) or 1
        try:
            with ThreadPoolExecutor(max_workers=max_workers) as executor:
                future_map = {executor.submit(_process_review, review): (review_id, source_review_id, user_id) for review, review_id, source_review_id, user_id in row_jobs}
                with SessionLocal() as session:
                    for future in as_completed(future_map):
                        review_id, source_review_id, user_id = future_map[future]
                        try:
                            results[review_id] = future.result()
                            results[review_id]["extra_data"]["source_review_id"] = source_review_id
                            results[review_id]["extra_data"]["import_task_id"] = task_id
                            _upsert_record_from_processed_session(
                                session=session,
                                review_id=review_id,
                                content=results[review_id].get("raw_content") or "",
                                score=score_map.get(review_id, 3),
                                processed=results[review_id],
                                display_status="待处理" if results[review_id].get("needs_human_review", True) else "已处理",
                                user_id=user_id,
                                user_name=user_id or "匿名用户",
                                source_label="评论",
                                user_level="普通用户",
                            )
                            processed += 1
                        except Exception:
                            failed += 1
                        progress = round((processed + failed) / max(expected_total or seen_rows, 1) * 100, 2)
                        _update_task(
                            task_id,
                            processed_rows=processed,
                            failed_rows=failed,
                            total_rows=expected_total or seen_rows,
                            progress=progress,
                            message=f"正在处理第 {processed + failed} / {expected_total or seen_rows} 条",
                        )
                    session.commit()
        except Exception as exc:
            failed += len(row_jobs)
            raise exc

        if _is_cancel_requested(task_id):
            break

    if _is_cancel_requested(task_id):
        _update_task(task_id, status="canceled", message="导入已中止")
    return {"processed_rows": processed, "failed_rows": failed, "total_rows": expected_total or seen_rows}


def start_import_task(*, task_id: str, raw_bytes: bytes) -> None:
    def _run() -> None:
        try:
            _update_task(task_id, status="processing", message="正在解析文件", processed_rows=0, failed_rows=0, progress=0.0)
            rows = list(_iter_csv_rows(raw_bytes))
            _update_task(task_id, status="processing", total_rows=len(rows), processed_rows=0, failed_rows=0, progress=0.0)
            if not rows:
                _update_task(task_id, status="failed", message="CSV 文件为空或格式不正确")
                return

            result = process_import_rows(task_id=task_id, rows=rows, total_rows=len(rows), batch_size=_IMPORT_BATCH_SIZE)
            if _is_cancel_requested(task_id):
                return
            processed = result["processed_rows"]
            failed = result["failed_rows"]
            progress = round(processed / max(len(rows), 1) * 100, 2)
            _update_task(
                task_id,
                processed_rows=processed,
                failed_rows=failed,
                progress=progress,
                message=f"正在处理第 {processed} / {len(rows)} 条",
            )
            _update_task(task_id, status="completed", progress=100.0, message="处理完成")
        except Exception as exc:  # pragma: no cover
            _update_task(task_id, status="failed", message=str(exc))

    threading.Thread(target=_run, daemon=True).start()


def iter_import_task_events(task_id: str) -> Iterable[dict[str, Any]]:
    last_payload = None
    while True:
        task = get_import_task(task_id)
        if not task:
            yield {"event": "error", "data": {"message": "task not found"}}
            return
        if task != last_payload:
            last_payload = task
            yield {"event": "progress", "data": task}
        if task["status"] in {"completed", "failed", "canceled"}:
            return
        time.sleep(0.2)
