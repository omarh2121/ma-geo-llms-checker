"""Command-line interface for ma-geo-llms-checker."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Optional, Sequence

import httpx

from . import __version__
from .checker import check_domain
from .models import CheckResult, LlmsFileResult

_STATUS_LABEL = {
    "allowed": "ALLOWED",
    "disallowed": "BLOCKED",
    "not_specified": "NOT SPECIFIED",
}


def _format_llms_line(item: LlmsFileResult) -> str:
    code = f"HTTP {item.status_code}" if item.status_code is not None else "NO RESPONSE"
    if not item.found:
        return f"  /{item.filename:<14} MISSING ({code})"
    validity = "VALID" if item.valid else "INVALID"
    details = (
        f"H1={'yes' if item.has_h1 else 'no'}, "
        f"blockquote={'yes' if item.has_blockquote else 'no'}, "
        f"H2 sections={len(item.sections)}, links={item.link_count}"
    )
    return f"  /{item.filename:<14} FOUND ({code}, {validity}; {details})"


def format_report(result: CheckResult) -> str:
    lines: list[str] = [
        f"MA GEO & llms.txt Checker v{__version__}",
        f"Target: {result.origin} (path checked: {result.path_checked})",
        "",
        "1. llms.txt Files",
        _format_llms_line(result.llms_txt),
    ]
    if result.llms_txt.found and result.llms_txt.errors:
        for err in result.llms_txt.errors:
            lines.append(f"     - {err}")

    lines.append(_format_llms_line(result.llms_full_txt))
    if result.llms_full_txt.found and result.llms_full_txt.errors:
        for err in result.llms_full_txt.errors:
            lines.append(f"     - {err}")

    robots_code = (
        f"HTTP {result.robots_status_code}"
        if result.robots_status_code is not None
        else "NO RESPONSE"
    )
    robots_state = f"FOUND ({robots_code})" if result.robots_found else f"MISSING ({robots_code})"

    lines.extend(
        [
            "",
            f"2. AI Crawler Access via /robots.txt [{robots_state}]",
            f"  {'Crawler':<20} {'Owner':<20} {'Status':<14} Matched Rule",
            f"  {'-' * 20} {'-' * 20} {'-' * 14} {'-' * 24}",
        ]
    )

    blocked = 0
    allowed = 0
    unspecified = 0
    for bot in result.ai_bots:
        if bot.status == "disallowed":
            blocked += 1
        elif bot.status == "allowed":
            allowed += 1
        else:
            unspecified += 1
        rule = bot.matched_rule or "-"
        lines.append(
            f"  {bot.bot_name:<20} {bot.owner:<20} {_STATUS_LABEL[bot.status]:<14} {rule}"
        )

    lines.extend(
        [
            "",
            f"Summary: {allowed} allowed, {blocked} blocked, {unspecified} not specified "
            f"(of {len(result.ai_bots)} AI crawlers).",
        ]
    )
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ma-geo-llms-checker",
        description=(
            "Check /llms.txt, /llms-full.txt, and AI crawler access (10 AI bots) "
            "in /robots.txt for any domain."
        ),
    )
    parser.add_argument(
        "target",
        help="Domain or URL to check (e.g. example.com or https://example.com)",
    )
    parser.add_argument(
        "--path",
        default="/",
        help="URL path to test against robots.txt rules (default: /)",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=15.0,
        help="HTTP request timeout in seconds (default: 15.0)",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="Output structured JSON instead of a terminal table",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    return parser


def main(
    argv: Optional[Sequence[str]] = None,
    *,
    transport: Optional[httpx.BaseTransport] = None,
) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        result = check_domain(
            args.target,
            path=args.path,
            timeout=args.timeout,
            transport=transport,
        )
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    if args.as_json:
        print(json.dumps(result.to_dict(), indent=2))
    else:
        print(format_report(result))
    return 0
