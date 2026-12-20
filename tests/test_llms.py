"""Unit tests for /llms.txt and /llms-full.txt Markdown validation."""

from ma_geo_llms_checker.llms import validate_llms_txt


def test_valid_llms_txt():
    sample = """# Example Docs

> Concise summary of the site for AI assistants.

## Documentation
- [Getting Started](https://example.com/docs/start): Quick setup guide
- [API Reference](https://example.com/docs/api): REST endpoints

## Company
- [Pricing](https://example.com/pricing)
"""
    res = validate_llms_txt(sample)
    assert res["valid"] is True
    assert res["has_h1"] is True
    assert res["has_blockquote"] is True
    assert res["sections"] == ["Documentation", "Company"]
    assert res["link_count"] == 3
    assert res["errors"] == []


def test_empty_llms_txt_is_invalid():
    res = validate_llms_txt("   \n\t  ")
    assert res["valid"] is False
    assert res["has_h1"] is False
    assert res["errors"] == ["File is empty."]


def test_missing_h1_h2_and_links_reports_all_errors():
    res = validate_llms_txt("Just a plain paragraph with no structure.")
    assert res["valid"] is False
    assert res["has_h1"] is False
    assert res["sections"] == []
    assert res["link_count"] == 0
    assert len(res["errors"]) == 3


def test_valid_without_blockquote():
    sample = """# Minimal Site

## Pages
- [Home](https://example.com/)
"""
    res = validate_llms_txt(sample)
    assert res["valid"] is True
    assert res["has_blockquote"] is False
    assert res["link_count"] == 1
