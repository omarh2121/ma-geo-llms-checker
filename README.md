# ma-geo-llms-checker

A lightweight, local Python CLI (MIT licensed) to check two foundational **GEO / AEO (AI Search)** signals on any domain:

1. **`/llms.txt` and `/llms-full.txt`** — HTTP status and basic `llmstxt.org` Markdown structure (H1 title, optional blockquote summary, H2 sections, and Markdown links).
2. **AI Crawler Access in `/robots.txt`** — RFC 9309 rule evaluation for 10 major AI crawlers:
   `GPTBot`, `OAI-SearchBot`, `ChatGPT-User`, `ClaudeBot`, `Claude-Web`, `anthropic-ai`, `Google-Extended`, `PerplexityBot`, `Applebot-Extended`, and `CCBot`.

Zero API keys. Zero telemetry. Only `httpx` as a runtime dependency.

## 30-Second Quickstart

```bash
pip install -e .
ma-geo-llms-checker https://example.com
```

Or run without installing the console script:

```bash
python -m ma_geo_llms_checker example.com
```

Need machine-readable output for scripts or CI?

```bash
ma-geo-llms-checker example.com --json
ma-geo-llms-checker example.com --path /docs
```

## Sample Terminal Output

```text
MA GEO & llms.txt Checker v0.1.0
Target: https://example.com (path checked: /)

1. llms.txt Files
  /llms.txt       FOUND (HTTP 200, VALID; H1=yes, blockquote=yes, H2 sections=2, links=6)
  /llms-full.txt  MISSING (HTTP 404)

2. AI Crawler Access via /robots.txt [FOUND (HTTP 200)]
  Crawler              Owner                Status         Matched Rule
  -------------------- -------------------- -------------- ------------------------
  GPTBot               OpenAI               BLOCKED        Disallow: /
  OAI-SearchBot        OpenAI Search        ALLOWED        Allow: /
  ChatGPT-User         OpenAI ChatGPT       ALLOWED        Allow: /
  ClaudeBot            Anthropic            ALLOWED        Allow: /
  Claude-Web           Anthropic            ALLOWED        Allow: /
  anthropic-ai         Anthropic            ALLOWED        Allow: /
  Google-Extended      Google Gemini        ALLOWED        Allow: /
  PerplexityBot        Perplexity AI        ALLOWED        Allow: /
  Applebot-Extended    Apple Intelligence   ALLOWED        Allow: /
  CCBot                Common Crawl         BLOCKED        Disallow: /

Summary: 8 allowed, 2 blocked, 0 not specified (of 10 AI crawlers).
```

## Free Checker vs. Full MA Local SEO + GEO Audit Tool

This repository is the free MIT teaser focused strictly on `llms.txt` validation and `robots.txt` AI crawler checks. If you need full client-ready audits, white-label reports, and `llms.txt` generation, check out the full tool:

| Feature | `ma-geo-llms-checker` (Free, MIT) | **MA Local SEO + GEO Website Audit Tool** |
| :--- | :---: | :---: |
| `/llms.txt` & `/llms-full.txt` status + Markdown check | Yes | Yes |
| 10 AI crawlers evaluated against `/robots.txt` (RFC 9309) | Yes | Yes |
| Terminal & JSON output | Yes | Yes |
| Full Technical SEO audit (0–100 score: HTTPS, metadata, headings, links, images, sitemaps, OG/Twitter, mobile) | — | Yes |
| GEO / AEO citability & JSON-LD structured data audit (including `sameAs` entity links like LinkedIn & Facebook) | — | Yes |
| Built-in `generate-llms-txt` command (crawls site and builds `llms.txt`) | — | Yes |
| White-label HTML / print-to-PDF client report + CSV issue export | — | Yes |
| 2 ready-to-use Claude Code / Cursor skills (`seo-geo-audit`, `llms-txt-generator`) | — | Yes |
| Automated test suite | Mocked `pytest` suite | 59/59 passing `pytest` tests |

**Get the full local CLI + white-label report generator:**
[MA Local SEO + GEO (AI Search) Website Audit Tool on Gumroad](https://omarhajimohamed.gumroad.com/l/nsuopg?code=LAUNCH20) — **$31.20 with 20% off code `LAUNCH20`** (regular price $39, one-time purchase, runs 100% locally).

## Development & Tests

All tests use `httpx.MockTransport` and make zero live network requests:

```bash
pip install -e ".[dev]"
pytest -v
```

## License

MIT — see [LICENSE](LICENSE). Copyright (c) 2026 Ma Web Agency.
