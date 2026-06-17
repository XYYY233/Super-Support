from __future__ import annotations

from app.core.categories import APP_REVIEW_CATEGORY_NAMES
from app.services.review_cleaner import infer_priority_from_score, infer_sentiment_from_score


BUG_KEYWORDS = ("crash", "crashed", "crashing", "bug", "freeze", "frozen", "stuck", "error", "failed", "broken", "slow", "lag")
ADS_KEYWORDS = ("ad", "ads", "advertising", "subscription", "paywall", "remove ads", "too many ads")
UX_KEYWORDS = ("feature", "ui", "ux", "experience", "annoying", "confusing", "hard to use", "navigation", "workflow", "menu", "button", "layout")
LOCALIZATION_KEYWORDS = ("language", "translate", "translation", "region", "localization", "country", "timezone", "currency")
NOISE_KEYWORDS = ("lol", "lmao", "ok", "okay", "nice", "good", "great", "test", "???")


def normalize_category(category: str | None) -> str:
    if category in APP_REVIEW_CATEGORY_NAMES:
        return category
    return "无意义/闲聊"


def heuristic_category(text: str) -> str:
    lowered = text.lower()
    if any(keyword in lowered for keyword in NOISE_KEYWORDS) and len(text.split()) <= 3:
        return "无意义/闲聊"
    if any(keyword in lowered for keyword in BUG_KEYWORDS):
        return "技术故障与Bug"
    if any(keyword in lowered for keyword in ADS_KEYWORDS):
        return "广告与商业化体验"
    if any(keyword in lowered for keyword in LOCALIZATION_KEYWORDS):
        return "本地化与区域内容"
    if any(keyword in lowered for keyword in UX_KEYWORDS):
        return "产品功能与用户体验"
    return "产品功能与用户体验"


def heuristic_summary(text: str, category: str) -> str:
    cleaned = text.strip()
    if not cleaned:
        return "内容过短，无法形成有效描述。"
    if category == "无意义/闲聊":
        return "这条评论没有明确业务信息，更像是闲聊、表情或噪声。"
    if "，" in cleaned:
        head = cleaned.split("，", 1)[0]
    elif "," in cleaned:
        head = cleaned.split(",", 1)[0]
    elif "。" in cleaned:
        head = cleaned.split("。", 1)[0]
    else:
        head = cleaned[:18]
    head = head.strip("，。！？!?；;：: ")
    if len(head) > 18:
        head = head[:18]
    if len(cleaned) <= 24:
        return f"内容主要是：{head or cleaned[:18]}"
    return f"内容大致在表达：{head or cleaned[:18]}。"


def heuristic_reply(category: str) -> str:
    if category == "技术故障与Bug":
        return "感谢反馈，我们已经记录这个问题，并会进一步排查具体原因。"
    if category == "广告与商业化体验":
        return "感谢反馈，我们会持续关注广告与商业化展示对体验的影响。"
    if category == "本地化与区域内容":
        return "感谢反馈，我们会重点检查本地化和区域内容适配问题。"
    if category == "无意义/闲聊":
        return "感谢您的留言，我们已经收到并记录。"
    return "感谢反馈，我们会持续优化产品功能与使用体验。"


def heuristic_reason(category: str, score: int, matched_keywords: list[str]) -> str:
    sentiment = infer_sentiment_from_score(score)
    base = f"score={score}, sentiment={sentiment}"
    if matched_keywords:
        return f"{base}, matched_keywords={','.join(matched_keywords)}"
    return base


def matched_keywords_for_category(text: str) -> tuple[str, list[str]]:
    lowered = text.lower()
    category = heuristic_category(lowered)
    keywords: list[str] = []
    keyword_sets = {
        "技术故障与Bug": BUG_KEYWORDS,
        "广告与商业化体验": ADS_KEYWORDS,
        "产品功能与用户体验": UX_KEYWORDS,
        "本地化与区域内容": LOCALIZATION_KEYWORDS,
        "无意义/闲聊": NOISE_KEYWORDS,
    }
    for keyword in keyword_sets.get(category, ()):
        if keyword in lowered:
            keywords.append(keyword)
    return category, keywords


def build_heuristic_result(text: str, score: int, is_noise: bool) -> dict:
    category, keywords = matched_keywords_for_category(text)
    if is_noise:
        category = "无意义/闲聊"
    sentiment = infer_sentiment_from_score(score)
    priority = infer_priority_from_score(score, is_noise)
    summary = heuristic_summary(text, category)
    reply_suggestion = heuristic_reply(category)
    reason = heuristic_reason(category, score, keywords)
    return {
        "category": normalize_category(category),
        "sentiment": sentiment,
        "priority": priority,
        "summary": summary,
        "reply_suggestion": reply_suggestion,
        "reason": reason,
        "needs_human_review": True,
        "extra_data": {
            "matched_keywords": keywords,
            "category_source": "heuristic",
        },
    }
