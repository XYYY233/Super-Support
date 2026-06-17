from __future__ import annotations

from collections import Counter
from typing import Iterable

from app.schemas.review import ReviewInput, ReviewProcessed
from app.services.ai_service import AIService
from app.services.review_cleaner import clean_review_content, infer_priority_from_score, infer_sentiment_from_score
from app.services.review_rules import build_heuristic_result, heuristic_reply


class ReviewPipeline:
    def __init__(self, ai_service: AIService | None = None) -> None:
        self.ai_service = ai_service or AIService()

    def process_one(self, review: ReviewInput) -> ReviewProcessed:
        cleaned = clean_review_content(review.content)

        if cleaned.is_noise:
            heuristic = build_heuristic_result(cleaned.cleaned_content, review.score, True)
            return self._to_processed(review, cleaned, heuristic)

        result = self.ai_service.classify_app_review(
            review_id=review.review_id,
            cleaned_content=cleaned.cleaned_content,
            raw_content=cleaned.raw_content,
            score=review.score,
            is_noise=cleaned.is_noise,
        )
        return self._to_processed(review, cleaned, result)

    def process_many(self, reviews: Iterable[ReviewInput]) -> list[ReviewProcessed]:
        return [self.process_one(review) for review in reviews]

    def summarize_batch(self, items: list[ReviewProcessed]) -> dict:
        category_counts = Counter(item.category for item in items)
        noise_count = sum(1 for item in items if item.is_noise)
        return {
            "total": len(items),
            "processed": len(items),
            "noise_count": noise_count,
            "category_counts": dict(category_counts),
        }

    def _to_processed(self, review: ReviewInput, cleaned, result: dict) -> ReviewProcessed:
        category = result.get("category") or "无意义/闲聊"
        sentiment = result.get("sentiment") or infer_sentiment_from_score(review.score)
        priority = result.get("priority") or infer_priority_from_score(review.score, cleaned.is_noise)
        summary = self._make_summary(result.get("summary"), cleaned.cleaned_content, cleaned.is_noise)
        reply_suggestion = result.get("reply_suggestion") or heuristic_reply(category)
        reason = result.get("reason") or ""
        extra_data = result.get("extra_data") or {}

        return ReviewProcessed(
            review_id=review.review_id,
            raw_content=cleaned.raw_content,
            cleaned_content=cleaned.cleaned_content,
            score=review.score,
            category=category,
            sentiment=sentiment,
            priority=priority,
            summary=summary,
            reply_suggestion=reply_suggestion,
            is_noise=cleaned.is_noise,
            noise_reason=cleaned.noise_reason,
            needs_human_review=bool(result.get("needs_human_review", True)),
            reason=reason,
            extra_data={
                **cleaned.__dict__,
                **extra_data,
            },
        )

    def _make_summary(self, summary: str | None, cleaned_content: str, is_noise: bool) -> str:
        text = (summary or "").strip()
        cleaned = cleaned_content.strip()
        if text and self._contains_chinese(text) and not self._looks_like_original(text, cleaned):
            return text

        if is_noise:
            return self._summarize_noise(cleaned)

        if cleaned:
            return self._summarize_content(cleaned)

        return "内容较短，无法明确概括。"

    def _looks_like_original(self, summary: str, cleaned_content: str) -> bool:
        if not cleaned_content:
            return False
        if summary == cleaned_content:
            return True
        if summary in cleaned_content and len(summary) >= max(8, len(cleaned_content) // 2):
            return True
        return False

    def _summarize_noise(self, cleaned_content: str) -> str:
        if cleaned_content:
            return f"内容较短或较杂，主要是闲聊或零散表达：{cleaned_content[:24]}"
        return "内容较短或较杂，主要是闲聊或零散表达。"

    def _summarize_content(self, cleaned_content: str) -> str:
        if "，" in cleaned_content:
            head = cleaned_content.split("，", 1)[0]
        elif "," in cleaned_content:
            head = cleaned_content.split(",", 1)[0]
        elif "。" in cleaned_content:
            head = cleaned_content.split("。", 1)[0]
        else:
            head = cleaned_content[:18]

        head = head.strip("，。！？!?；;：: ")
        if len(head) > 18:
            head = head[:18]

        if len(cleaned_content) <= 24:
            return f"内容主要是：{head or cleaned_content[:18]}"
        return f"内容大致在表达：{head or cleaned_content[:18]}。"

    def _contains_chinese(self, text: str) -> bool:
        return any("\u4e00" <= ch <= "\u9fff" for ch in text)


def to_review_input(review_id: str, content: str, score: int) -> ReviewInput:
    return ReviewInput(review_id=review_id, content=content, score=score)
