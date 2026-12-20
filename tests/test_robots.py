"""Unit tests for RFC 9309 robots.txt parsing and AI crawler evaluation."""

from ma_geo_llms_checker.robots import AI_BOTS, RobotsTxt


def test_evaluates_all_ten_ai_bots():
    robots = RobotsTxt.parse(
        """
        User-agent: *
        Allow: /

        User-agent: GPTBot
        Disallow: /

        User-agent: ClaudeBot
        Disallow: /
        """
    )
    results = {r.bot_name: r for r in robots.evaluate_ai_bots()}
    assert len(results) == 10
    assert len(AI_BOTS) == 10
    assert results["GPTBot"].status == "disallowed"
    assert results["ClaudeBot"].status == "disallowed"
    assert results["PerplexityBot"].status == "allowed"
    assert results["Google-Extended"].status == "allowed"
    assert results["OAI-SearchBot"].status == "allowed"
    assert results["ChatGPT-User"].status == "allowed"
    assert results["Claude-Web"].status == "allowed"
    assert results["anthropic-ai"].status == "allowed"
    assert results["Applebot-Extended"].status == "allowed"
    assert results["CCBot"].status == "allowed"


def test_longest_path_and_allow_tiebreaker():
    robots = RobotsTxt.parse(
        """
        User-agent: PerplexityBot
        Disallow: /docs
        Allow: /docs/public
        Disallow: /exact
        Allow: /exact
        """
    )
    assert robots.evaluate("PerplexityBot", "/docs/private").status == "disallowed"
    assert robots.evaluate("PerplexityBot", "/docs/public/guide").status == "allowed"
    # Equal path length tie favors Allow per RFC 9309 section 2.2.2
    assert robots.evaluate("PerplexityBot", "/exact").status == "allowed"


def test_wildcards_and_end_anchor():
    robots = RobotsTxt.parse(
        """
        User-agent: GPTBot
        Disallow: /*.pdf$
        Allow: /
        """
    )
    assert robots.evaluate("GPTBot", "/whitepaper.pdf").status == "disallowed"
    assert robots.evaluate("GPTBot", "/whitepaper.pdf/preview").status == "allowed"
    assert robots.evaluate("GPTBot", "/blog/post").status == "allowed"


def test_empty_disallow_allows_all():
    robots = RobotsTxt.parse(
        """
        User-agent: *
        Disallow:
        """
    )
    res = robots.evaluate("ClaudeBot", "/")
    assert res.status == "allowed"
    assert res.matched_rule is None


def test_missing_or_unfetched_robots_marks_not_specified():
    robots = RobotsTxt.empty(fetched=False)
    results = robots.evaluate_ai_bots()
    assert len(results) == 10
    assert all(r.status == "not_specified" for r in results)


def test_specific_group_overrides_wildcard():
    robots = RobotsTxt.parse(
        """
        User-agent: *
        Disallow: /

        User-agent: OAI-SearchBot
        Allow: /
        """
    )
    assert robots.evaluate("OAI-SearchBot", "/").status == "allowed"
    assert robots.evaluate("GPTBot", "/").status == "disallowed"
