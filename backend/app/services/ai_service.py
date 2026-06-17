from __future__ import annotations

import json
from typing import Any

from openai import OpenAI

from app.core.categories import APP_REVIEW_CATEGORY_NAMES
from app.core.config import get_settings
from app.services.review_rules import build_heuristic_result, heuristic_reply, normalize_category


class AIService:
    REQUEST_TIMEOUT_SECONDS = 30.0

    def __init__(self) -> None:
        self.settings = get_settings()
        self.enabled = bool(self.settings.dashscope_api_key)
        self.request_timeout_seconds = self.REQUEST_TIMEOUT_SECONDS
        self.client = (
            OpenAI(
                api_key=self.settings.dashscope_api_key,
                base_url=self.settings.compatible_base_url,
                timeout=self.request_timeout_seconds,
                max_retries=0,
            )
            if self.enabled
            else None
        )

    def classify_app_review(
        self,
        *,
        review_id: str,
        cleaned_content: str,
        raw_content: str,
        score: int,
        is_noise: bool,
    ) -> dict[str, Any]:
        if not self.enabled or not self.client:
            result = build_heuristic_result(cleaned_content or raw_content, score, is_noise)
            result["extra_data"]["summary_source"] = "heuristic"
            return {"review_id": review_id, **result}

        try:
            content = self._stream_json_completion(
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "你是客服工单分析助手，负责对应用商店评论进行分类和中文概述。"
                            "请只返回合法 JSON，不要输出任何额外解释。"
                            "【严格要求】\n"
                            "1. summary 必须是对原文意思的中文概述，不要直接照抄原文，不要逐字翻译。"
                            "2. summary 必须比原文更短、更概括，且不能出现“反馈了什么问题”“主要反映了什么”这类分析句式。"
                            "3. 分类必须从允许列表中选择，情绪必须使用中文：正向、中性、负向。"
                            "4. 如果内容没有明确业务语义、过短，或只是闲聊/表情/噪声，分类填“无意义/闲聊”。"
                            "5. 只返回 JSON，不要 Markdown，不要解释。\n"
                            f"允许的分类：{', '.join(APP_REVIEW_CATEGORY_NAMES)}"
                        ),
                    },
                    {
                        "role": "user",
                        "content": json.dumps(
                            {
                                "review_id": review_id,
                                "score": score,
                                "raw_content": raw_content,
                                "cleaned_content": cleaned_content,
                                "allowed_categories": APP_REVIEW_CATEGORY_NAMES,
                                "requirements": {
                                    "summary_language": "zh-CN",
                                    "summary_style": "concise_chinese_paraphrase",
                                    "reply_suggestion_language": "zh-CN",
                                    "reason_language": "zh-CN",
                                },
                            },
                            ensure_ascii=False,
                        ),
                    },
                ],
            )
            payload = json.loads(content)
            category = normalize_category(payload.get("category"))
            summary = payload.get("summary", "")
            if not isinstance(summary, str) or not summary.strip():
                summary = cleaned_content[:80]
            elif summary.strip() == cleaned_content.strip():
                summary = cleaned_content[:80]
            reply_suggestion = payload.get("reply_suggestion", "")
            if not isinstance(reply_suggestion, str) or not reply_suggestion.strip():
                reply_suggestion = heuristic_reply(category)
            result = {
                "category": category,
                "sentiment": payload.get("sentiment", "中性"),
                "priority": payload.get("priority", "P2"),
                "summary": summary.strip(),
                "reply_suggestion": reply_suggestion.strip(),
                "reason": payload.get("reason", "model"),
                "needs_human_review": bool(payload.get("needs_human_review", True)),
                "extra_data": payload.get("extra_data", {}),
            }
            result["extra_data"]["summary_source"] = "ai"
            return {"review_id": review_id, **result}
        except Exception as exc:  # pragma: no cover
            fallback = build_heuristic_result(cleaned_content or raw_content, score, is_noise)
            fallback["extra_data"]["openai_error"] = str(exc)
            fallback["extra_data"]["summary_source"] = "fallback_error"
            return {"review_id": review_id, **fallback}

    def _stream_json_completion(self, *, messages: list[dict[str, str]]) -> str:
        completion = self.client.chat.completions.create(
            model=self.settings.qwen_model,
            temperature=self.settings.openai_temperature,
            messages=messages,
            extra_body={"enable_thinking": True},
            timeout=self.request_timeout_seconds,
            stream=False,
        )
        message = completion.choices[0].message
        content = getattr(message, "content", None)
        if isinstance(content, list):
            text = "".join(part.get("text", "") for part in content if isinstance(part, dict))
            return text.strip() or "{}"
        if isinstance(content, str):
            return content.strip() or "{}"
        return "{}"
