"""RFC 9309 compliant robots.txt parser focused on AI-crawler evaluation."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional

from .models import BotAccessResult

# The 10 major AI crawlers evaluated by this checker: (user-agent token, owner).
AI_BOTS: list[tuple[str, str]] = [
    ("GPTBot", "OpenAI"),
    ("OAI-SearchBot", "OpenAI Search"),
    ("ChatGPT-User", "OpenAI ChatGPT"),
    ("ClaudeBot", "Anthropic"),
    ("Claude-Web", "Anthropic"),
    ("anthropic-ai", "Anthropic"),
    ("Google-Extended", "Google Gemini"),
    ("PerplexityBot", "Perplexity AI"),
    ("Applebot-Extended", "Apple Intelligence"),
    ("CCBot", "Common Crawl"),
]


@dataclass
class RobotsRule:
    path: str
    allow: bool

    def specificity(self) -> int:
        return len(self.path)

    def matches(self, path: str) -> bool:
        return bool(_compile_pattern(self.path).match(path))


@dataclass
class RobotsGroup:
    user_agents: list[str] = field(default_factory=list)
    rules: list[RobotsRule] = field(default_factory=list)


def _compile_pattern(pattern: str) -> re.Pattern[str]:
    ends_anchor = pattern.endswith("$")
    body = pattern[:-1] if ends_anchor else pattern
    parts = body.split("*")
    escaped = ".*".join(re.escape(part) for part in parts)
    regex = f"^{escaped}" + ("$" if ends_anchor else "")
    return re.compile(regex)


class RobotsTxt:
    """Minimal RFC 9309 parser for evaluating AI crawler rules."""

    def __init__(
        self,
        groups: list[RobotsGroup],
        sitemaps: list[str],
        fetched: bool = True,
    ) -> None:
        self.groups = groups
        self.sitemaps = sitemaps
        self.fetched = fetched

    @classmethod
    def parse(cls, content: str) -> "RobotsTxt":
        groups: list[RobotsGroup] = []
        sitemaps: list[str] = []
        current: Optional[RobotsGroup] = None
        in_group_block = False

        for raw_line in content.splitlines():
            line = raw_line.split("#", 1)[0].strip()
            if not line or ":" not in line:
                continue
            field_name, _, value = line.partition(":")
            field_name = field_name.strip().lower()
            value = value.strip()

            if field_name == "user-agent":
                if current is not None and in_group_block:
                    current = None
                if current is None:
                    current = RobotsGroup()
                    groups.append(current)
                    in_group_block = False
                current.user_agents.append(value.lower())
            elif field_name in ("allow", "disallow"):
                if current is None:
                    continue
                in_group_block = True
                if value == "" and field_name == "disallow":
                    # Empty Disallow means allow everything.
                    continue
                current.rules.append(RobotsRule(path=value, allow=(field_name == "allow")))
            elif field_name == "sitemap":
                if value:
                    sitemaps.append(value)

        return cls(groups=groups, sitemaps=sitemaps, fetched=True)

    @classmethod
    def empty(cls, fetched: bool = False) -> "RobotsTxt":
        return cls(groups=[], sitemaps=[], fetched=fetched)

    def _select_group(self, user_agent: str) -> Optional[RobotsGroup]:
        ua_lower = user_agent.lower()
        specific_matches = [
            group
            for group in self.groups
            if any(
                tok != "*" and (tok == ua_lower or tok in ua_lower)
                for tok in group.user_agents
            )
        ]
        if specific_matches:
            def best_token_len(group: RobotsGroup) -> int:
                return max(
                    (len(tok) for tok in group.user_agents if tok != "*" and tok in ua_lower),
                    default=0,
                )

            return max(specific_matches, key=best_token_len)

        wildcard_matches = [g for g in self.groups if "*" in g.user_agents]
        if wildcard_matches:
            return wildcard_matches[0]
        return None

    def evaluate(self, user_agent: str, path: str = "/") -> BotAccessResult:
        if not self.fetched or not self.groups:
            return BotAccessResult(
                bot_name=user_agent, owner="", status="not_specified", matched_rule=None
            )

        group = self._select_group(user_agent)
        if group is None:
            return BotAccessResult(
                bot_name=user_agent, owner="", status="not_specified", matched_rule=None
            )

        matching_rules = [rule for rule in group.rules if rule.matches(path)]
        if not matching_rules:
            return BotAccessResult(
                bot_name=user_agent, owner="", status="allowed", matched_rule=None
            )

        # Longest matching path wins; ties favor Allow (RFC 9309 section 2.2.2).
        best = max(matching_rules, key=lambda r: (r.specificity(), r.allow))
        status = "allowed" if best.allow else "disallowed"
        return BotAccessResult(
            bot_name=user_agent,
            owner="",
            status=status,
            matched_rule=f"{'Allow' if best.allow else 'Disallow'}: {best.path}",
        )

    def evaluate_ai_bots(self, path: str = "/") -> list[BotAccessResult]:
        results: list[BotAccessResult] = []
        for bot_name, owner in AI_BOTS:
            result = self.evaluate(bot_name, path)
            result.owner = owner
            results.append(result)
        return results
