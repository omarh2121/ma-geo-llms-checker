"""Data models for ma-geo-llms-checker."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Optional


@dataclass
class BotAccessResult:
    bot_name: str
    owner: str
    status: str  # "allowed" | "disallowed" | "not_specified"
    matched_rule: Optional[str] = None


@dataclass
class LlmsFileResult:
    filename: str
    url: str
    found: bool
    status_code: Optional[int]
    content_length: int = 0
    valid: bool = False
    has_h1: bool = False
    has_blockquote: bool = False
    sections: list[str] = field(default_factory=list)
    link_count: int = 0
    errors: list[str] = field(default_factory=list)
    error: Optional[str] = None


@dataclass
class CheckResult:
    origin: str
    path_checked: str
    robots_url: str
    robots_found: bool
    robots_status_code: Optional[int]
    robots_error: Optional[str]
    llms_txt: LlmsFileResult
    llms_full_txt: LlmsFileResult
    ai_bots: list[BotAccessResult] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
