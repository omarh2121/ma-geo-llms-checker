"""Basic Markdown structure validator for /llms.txt and /llms-full.txt (llmstxt.org)."""

from __future__ import annotations

import re
from typing import Any

_LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
_H2_RE = re.compile(r"^##\s+(.+)$", re.MULTILINE)


def validate_llms_txt(content: str) -> dict[str, Any]:
    """Validate basic llmstxt.org Markdown structure (H1, optional blockquote, H2s, links)."""
    errors: list[str] = []
    stripped = content.strip()

    if not stripped:
        return {
            "valid": False,
            "has_h1": False,
            "has_blockquote": False,
            "sections": [],
            "link_count": 0,
            "errors": ["File is empty."],
        }

    lines = stripped.splitlines()
    has_h1 = lines[0].strip().startswith("# ")
    if not has_h1:
        errors.append("First non-empty line must be an H1 title (e.g. '# Site Name').")

    has_blockquote = any(line.strip().startswith(">") for line in lines)
    sections = _H2_RE.findall(content)
    links = _LINK_RE.findall(content)

    if not sections:
        errors.append("No H2 ('## Section') sections found.")
    if not links:
        errors.append("No Markdown links ('[text](url)') found.")

    return {
        "valid": not errors,
        "has_h1": has_h1,
        "has_blockquote": has_blockquote,
        "sections": sections,
        "link_count": len(links),
        "errors": errors,
    }
