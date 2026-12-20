"""Deterministic end-to-end tests using httpx.MockTransport (zero live network calls)."""

from __future__ import annotations

import json

import httpx
import pytest

from ma_geo_llms_checker.checker import check_domain, normalize_origin
from ma_geo_llms_checker.cli import main


def _mock_transport(routes: dict[str, tuple[int, str]]) -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if url in routes:
            status, body = routes[url]
            return httpx.Response(status_code=status, text=body)
        return httpx.Response(status_code=404, text="Not Found")

    return httpx.MockTransport(handler)


def test_normalize_origin_accepts_bare_domain_and_full_url():
    assert normalize_origin("example.com") == "https://example.com"
    assert normalize_origin("https://example.com/blog/post?x=1") == "https://example.com"
    assert normalize_origin("http://localhost:8080/page") == "http://localhost:8080"


def test_normalize_origin_rejects_invalid_inputs():
    with pytest.raises(ValueError):
        normalize_origin("")
    with pytest.raises(ValueError):
        normalize_origin("ftp://example.com")


def test_check_domain_full_hit():
    transport = _mock_transport(
        {
            "https://example.com/llms.txt": (
                200,
                "# Example\n\n> Summary\n\n## Docs\n- [Home](https://example.com/)\n",
            ),
            "https://example.com/llms-full.txt": (
                200,
                "# Example Full\n\n## Guide\n- [Guide](https://example.com/guide)\n",
            ),
            "https://example.com/robots.txt": (
                200,
                "User-agent: *\nAllow: /\n\nUser-agent: CCBot\nDisallow: /\n",
            ),
        }
    )

    result = check_domain("example.com", transport=transport)
    assert result.origin == "https://example.com"
    assert result.llms_txt.found is True
    assert result.llms_txt.valid is True
    assert result.llms_full_txt.found is True
    assert result.llms_full_txt.valid is True
    assert result.robots_found is True
    by_bot = {b.bot_name: b.status for b in result.ai_bots}
    assert by_bot["CCBot"] == "disallowed"
    assert by_bot["GPTBot"] == "allowed"
    assert by_bot["ClaudeBot"] == "allowed"


def test_check_domain_missing_files():
    transport = _mock_transport({})
    result = check_domain("https://missing.test", transport=transport)
    assert result.llms_txt.found is False
    assert result.llms_txt.status_code == 404
    assert result.llms_full_txt.found is False
    assert result.robots_found is False
    assert all(b.status == "not_specified" for b in result.ai_bots)


def test_check_domain_handles_network_errors_gracefully():
    def failing_handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("Connection refused", request=request)

    result = check_domain("https://down.test", transport=httpx.MockTransport(failing_handler))
    assert result.llms_txt.found is False
    assert result.llms_txt.status_code is None
    assert result.llms_txt.error is not None
    assert result.robots_found is False
    assert result.robots_error is not None


def test_cli_human_output(capsys: pytest.CaptureFixture[str]):
    transport = _mock_transport(
        {
            "https://acme.test/llms.txt": (
                200,
                "# Acme\n\n## Docs\n- [API](https://acme.test/api)\n",
            ),
            "https://acme.test/robots.txt": (
                200,
                "User-agent: *\nAllow: /\n\nUser-agent: GPTBot\nDisallow: /\n",
            ),
        }
    )
    exit_code = main(["acme.test"], transport=transport)
    captured = capsys.readouterr()
    assert exit_code == 0
    assert "Target: https://acme.test" in captured.out
    assert "/llms.txt" in captured.out
    assert "FOUND (HTTP 200, VALID;" in captured.out
    assert "/llms-full.txt" in captured.out
    assert "MISSING (HTTP 404)" in captured.out
    assert "GPTBot" in captured.out
    assert "BLOCKED" in captured.out
    assert "Summary: 9 allowed, 1 blocked, 0 not specified (of 10 AI crawlers)." in captured.out


def test_cli_json_output(capsys: pytest.CaptureFixture[str]):
    transport = _mock_transport(
        {
            "https://acme.test/robots.txt": (200, "User-agent: *\nAllow: /\n"),
        }
    )
    exit_code = main(["https://acme.test", "--json"], transport=transport)
    captured = capsys.readouterr()
    assert exit_code == 0
    payload = json.loads(captured.out)
    assert payload["origin"] == "https://acme.test"
    assert payload["robots_found"] is True
    assert len(payload["ai_bots"]) == 10
    assert payload["llms_txt"]["found"] is False


def test_cli_invalid_target_returns_exit_code_2(capsys: pytest.CaptureFixture[str]):
    exit_code = main(["ftp://not-http.test"])
    captured = capsys.readouterr()
    assert exit_code == 2
    assert "Error:" in captured.err
