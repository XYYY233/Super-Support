from __future__ import annotations

from types import SimpleNamespace

from app.schemas.review import ReviewInput
from app.services import ai_service as ai_service_module
from app.services.review_pipeline import ReviewPipeline
from app.services import review_store


class DummyAIService:
    def __init__(self) -> None:
        self.calls: list[dict[str, object]] = []

    def classify_app_review(self, **kwargs):
        self.calls.append(kwargs)
        return {
            "review_id": kwargs["review_id"],
            "category": "产品功能与体验",
            "sentiment": "正向",
            "priority": "P3",
            "summary": "人工理解后形成的摘要",
            "reply_suggestion": "感谢反馈",
            "reason": "model",
            "needs_human_review": False,
            "extra_data": {},
        }


def test_pipeline_skips_ai_for_noise_reviews() -> None:
    ai = DummyAIService()
    pipeline = ReviewPipeline(ai_service=ai)  # type: ignore[arg-type]

    result = pipeline.process_one(ReviewInput(review_id="r1", content="好", score=5))

    assert ai.calls == []
    assert result.is_noise is True
    assert result.needs_human_review is True
    assert result.summary.startswith("内容较短")


def test_process_import_rows_chunks_inputs_and_skips_noise(monkeypatch) -> None:
    calls: list[dict[str, object]] = []
    saved_batches: list[list[dict[str, object]]] = []

    class FakePipeline:
        def process_one(self, review: ReviewInput):
            calls.append({"review_id": review.review_id, "content": review.content, "score": review.score})
            return SimpleNamespace(
                model_dump=lambda: {
                    "review_id": review.review_id,
                    "raw_content": review.content,
                    "cleaned_content": review.content.strip(),
                    "score": review.score,
                    "category": "产品功能与体验",
                    "sentiment": "正向",
                    "priority": "P3",
                    "summary": f"摘要:{review.review_id}",
                    "reply_suggestion": "感谢反馈",
                    "is_noise": False,
                    "noise_reason": None,
                    "needs_human_review": False,
                    "reason": "model",
                    "extra_data": {},
                }
            )

    monkeypatch.setattr(review_store, "_PIPELINE", FakePipeline())
    monkeypatch.setattr(review_store, "upsert_record_from_processed", lambda **kwargs: saved_batches.append([kwargs]))
    monkeypatch.setattr(review_store, "_update_task", lambda *args, **kwargs: None)

    rows = [
        {"reviewId": "1", "content": "这个功能很好用，体验不错", "score": "5"},
        {"reviewId": "2", "content": "ok", "score": "4"},
        {"reviewId": "3", "content": "希望支持导出", "score": "4"},
    ]

    processed = review_store.process_import_rows(task_id="task1", rows=rows, batch_size=2)

    assert processed["processed_rows"] == 3
    assert processed["failed_rows"] == 0
    assert len(calls) == 2
    assert len(saved_batches) == 2


def test_ai_service_applies_timeout_and_falls_back_on_timeout(monkeypatch) -> None:
    captured_kwargs: dict[str, object] = {}

    class DummyCompletions:
        def create(self, **kwargs):
            self.last_call = kwargs
            raise TimeoutError("request timed out")

    class DummyChat:
        def __init__(self) -> None:
            self.completions = DummyCompletions()

    class DummyOpenAI:
        def __init__(self, **kwargs):
            captured_kwargs.update(kwargs)
            self.chat = DummyChat()

    monkeypatch.setattr(
        ai_service_module,
        "get_settings",
        lambda: SimpleNamespace(
            dashscope_api_key="test-key",
            compatible_base_url="https://example.com/v1",
            qwen_model="qwen-plus",
            openai_temperature=0.1,
        ),
    )
    monkeypatch.setattr(ai_service_module, "OpenAI", DummyOpenAI)

    service = ai_service_module.AIService()
    result = service.classify_app_review(
        review_id="r1",
        cleaned_content="这个产品很好用，体验不错",
        raw_content="这个产品很好用，体验不错",
        score=5,
        is_noise=False,
    )

    assert captured_kwargs["timeout"] == service.request_timeout_seconds
    assert captured_kwargs["max_retries"] == 0
    assert result["review_id"] == "r1"
    assert result["extra_data"]["summary_source"] == "fallback_error"
    assert "timed out" in result["extra_data"]["openai_error"]
