"""Core HTTP checker for /llms.txt, /llms-full.txt, and /robots.txt AI crawlers."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional
from urllib.parse import urljoin, urlparse

import httpx

from .llms import validate_llms_txt
from .models import CheckResult, LlmsFileResult
from .robots import RobotsTxt

DEFAULT_USER_AGENT = "ma-geo-llms-checker/0.1.0 (+https://mawebagency.dk)"


@dataclass
class _FetchResponse:
    status_code: Optional[int]
    text: str
    error: Optional[str] = None

    @property
    def ok(self) -> bool:
        return self.error is None and self.status_code is not None and self.status_code < 400


def normalize_origin(target: str) -> str:
    """Normalize a bare domain or URL into a scheme://host[:port] origin."""
    cleaned = target.strip()
    if not cleaned:
        raise ValueError("Target domain or URL cannot be empty.")
    if "://" not in cleaned:
        cleaned = f"https://{cleaned}"
    parsed = urlparse(cleaned)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError(f"Invalid URL or domain: {target!r}")
    return f"{parsed.scheme}://{parsed.netloc}"


def _fetch_text(client: httpx.Client, url: str) -> _FetchResponse:
    try:
        response = client.get(url)
    except httpx.HTTPError as exc:
        return _FetchResponse(status_code=None, text="", error=f"{type(exc).__name__}: {exc}")
    return _FetchResponse(status_code=response.status_code, text=response.text, error=None)


def _check_llms_file(client: httpx.Client, origin: str, filename: str) -> LlmsFileResult:
    target_url = urljoin(origin + "/", filename)
    resp = _fetch_text(client, target_url)
    found = resp.ok and bool(resp.text.strip())
    if not found:
        err_msg = resp.error or (
            f"HTTP {resp.status_code}" if resp.status_code is not None else "Not found."
        )
        return LlmsFileResult(
            filename=filename,
            url=target_url,
            found=False,
            status_code=resp.status_code,
            content_length=0,
            valid=False,
            errors=[err_msg],
            error=resp.error,
        )

    validation = validate_llms_txt(resp.text)
    return LlmsFileResult(
        filename=filename,
        url=target_url,
        found=True,
        status_code=resp.status_code,
        content_length=len(resp.text),
        valid=validation["valid"],
        has_h1=validation["has_h1"],
        has_blockquote=validation["has_blockquote"],
        sections=validation["sections"],
        link_count=validation["link_count"],
        errors=validation["errors"],
        error=None,
    )


def check_domain(
    target: str,
    *,
    path: str = "/",
    timeout: float = 15.0,
    transport: Optional[httpx.BaseTransport] = None,
    user_agent: str = DEFAULT_USER_AGENT,
) -> CheckResult:
    """Check /llms.txt, /llms-full.txt, and /robots.txt AI crawler access for a domain."""
    origin = normalize_origin(target)
    robots_url = urljoin(origin + "/", "robots.txt")

    with httpx.Client(
        timeout=timeout,
        transport=transport,
        follow_redirects=True,
        headers={"User-Agent": user_agent},
    ) as client:
        llms_txt = _check_llms_file(client, origin, "llms.txt")
        llms_full_txt = _check_llms_file(client, origin, "llms-full.txt")
        robots_resp = _fetch_text(client, robots_url)

    robots_found = robots_resp.ok
    robots = RobotsTxt.parse(robots_resp.text) if robots_found else RobotsTxt.empty(fetched=False)
    ai_bots = robots.evaluate_ai_bots(path=path)

    return CheckResult(
        origin=origin,
        path_checked=path,
        robots_url=robots_url,
        robots_found=robots_found,
        robots_status_code=robots_resp.status_code,
        robots_error=robots_resp.error,
        llms_txt=llms_txt,
        llms_full_txt=llms_full_txt,
        ai_bots=ai_bots,
    )
