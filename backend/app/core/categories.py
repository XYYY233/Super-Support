from __future__ import annotations

APP_REVIEW_CATEGORIES = [
    {
        "name": "技术故障与Bug",
        "description": "崩溃、闪退、卡顿、加载失败、登录异常、功能不可用等技术性问题。",
    },
    {
        "name": "广告与商业化体验",
        "description": "广告过多、插屏打扰、会员订阅、付费墙、商业化干扰体验等问题。",
    },
    {
        "name": "产品功能与用户体验",
        "description": "功能缺失、交互不顺、流程不合理、性能体验、易用性相关反馈。",
    },
    {
        "name": "本地化与区域内容",
        "description": "语言翻译、地区适配、时区、货币、本地内容和区域限制相关问题。",
    },
    {
        "name": "无意义/闲聊",
        "description": "内容过短、缺乏明确业务信号、表情、口水话、无有效反馈信息。",
    },
]

APP_REVIEW_CATEGORY_NAMES = [item["name"] for item in APP_REVIEW_CATEGORIES]

APP_REVIEW_CATEGORY_HELP = "\n".join(
    f"- {item['name']}: {item['description']}" for item in APP_REVIEW_CATEGORIES
)
