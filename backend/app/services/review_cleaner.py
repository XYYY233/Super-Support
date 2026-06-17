from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass


ZERO_WIDTH = ("\u200b", "\u200c", "\u200d", "\ufeff")
REPEATED_CHARS_RE = re.compile(r"(.)\1{5,}")
WHITESPACE_RE = re.compile(r"\s+")
URL_RE = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
ONLY_SYMBOLS_RE = re.compile(r"^[\W_]+$")
ENGLISH_STOPWORDS = {
    "ok",
    "okay",
    "nice",
    "good",
    "great",
    "thanks",
    "thank",
    "test",
    "hello",
    "hi",
    "lol",
    "lmao",
    "wow",
}


@dataclass(frozen=True)
class CleanResult:
    raw_content: str
    cleaned_content: str
    content_length: int
    is_noise: bool
    noise_reason: str | None = None


def normalize_text(text: str | None) -> str:
    if not text:
        return ""

    normalized = unicodedata.normalize("NFKC", text)
    for token in ZERO_WIDTH:
        normalized = normalized.replace(token, "")
    normalized = normalized.replace("\r", " ").replace("\n", " ").replace("\t", " ")
    normalized = URL_RE.sub(" ", normalized)
    normalized = WHITESPACE_RE.sub(" ", normalized).strip()
    return normalized


def detect_noise(text: str) -> tuple[bool, str | None]:
    if not text:
        return True, "empty_content"

    normalized = text.strip()
    lowered = normalized.lower()

    if len(normalized) < 4:
        return True, "too_short"

    if ONLY_SYMBOLS_RE.fullmatch(normalized):
        return True, "only_symbols"

    if REPEATED_CHARS_RE.search(normalized):
        return True, "repeated_characters"

    token_count = len(normalized.split())
    alpha_ratio = sum(ch.isalpha() for ch in normalized) / max(len(normalized), 1)
    digit_ratio = sum(ch.isdigit() for ch in normalized) / max(len(normalized), 1)
    has_cjk = any("\u4e00" <= ch <= "\u9fff" for ch in normalized)
    has_ascii_letters = any(ch.isascii() and ch.isalpha() for ch in normalized)

    if lowered in ENGLISH_STOPWORDS and len(normalized) <= 5:
        return True, "generic_short_ack"

    if token_count <= 2 and not has_cjk and alpha_ratio < 0.25 and len(normalized) < 18:
        return True, "low_information"

    if not has_cjk and has_ascii_letters and token_count <= 3 and len(normalized) < 12:
        return True, "low_semantic_density"

    if digit_ratio >= 0.85:
        return True, "mostly_digits"

    return False, None


def clean_review_content(content: str | None) -> CleanResult:
    raw_content = content or ""
    cleaned_content = normalize_text(raw_content)
    is_noise, noise_reason = detect_noise(cleaned_content)
    return CleanResult(
        raw_content=raw_content,
        cleaned_content=cleaned_content,
        content_length=len(cleaned_content),
        is_noise=is_noise,
        noise_reason=noise_reason,
    )


def infer_sentiment_from_score(score: int) -> str:
    if score <= 2:
        return "负向"
    if score == 3:
        return "中性"
    return "正向"


def infer_priority_from_score(score: int, is_noise: bool) -> str:
    if is_noise:
        return "P3"
    if score <= 1:
        return "P0"
    if score == 2:
        return "P1"
    if score == 3:
        return "P2"
    return "P3"
