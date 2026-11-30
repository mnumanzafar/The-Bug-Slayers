"""
Robots.txt compliance checker, AI Bot Access Auditor (GPTBot, Google-Extended, PerplexityBot,
ClaudeBot, Bytespider, CCBot, Applebot-Extended), and /llms.txt quality grader.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

from contracts.core_schemas import AIBotRule, LlmsTxtGrade

DEFAULT_AI_BOTS: List[str] = [
    "GPTBot",
    "Google-Extended",
    "PerplexityBot",
    "ClaudeBot",
    "Bytespider",
    "CCBot",
    "Applebot-Extended",
]


@dataclass
class ParsedRobotsPolicy:
    """Structured result of parsing a domain's robots.txt file."""

    robots_url: str
    exists: bool
    raw_content: str = ""
    target_allowed: bool = True
    crawl_delay_sec: Optional[float] = None
    sitemap_urls: List[str] = field(default_factory=list)
    ai_bot_rules: List[AIBotRule] = field(default_factory=list)


class RobotsTxtChecker:
    """
    Parses robots.txt for both ethical crawler compliance and Module 1 AI-Bot readiness auditing,
    plus /llms.txt structural quality grading (project_scope_and_dataset.md §3.1).
    """

    def __init__(self, user_agent: str = "TheBugSlayersAuditBot/2.1") -> None:
        self.user_agent = user_agent

    @staticmethod
    def build_robots_url(target_url: str) -> str:
        parsed = urlparse(target_url.strip())
        return f"{parsed.scheme}://{parsed.netloc}/robots.txt"

    @staticmethod
    def build_llms_txt_url(target_url: str) -> str:
        parsed = urlparse(target_url.strip())
        return f"{parsed.scheme}://{parsed.netloc}/llms.txt"

    def parse_robots_txt(
        self,
        target_url: str,
        raw_robots_txt: Optional[str],
        status_code: int = 200,
        ai_bots: Optional[Sequence[str]] = None,
    ) -> ParsedRobotsPolicy:
        """
        Parse raw robots.txt text and evaluate access for target_url and AI crawlers.
        If robots.txt is missing (404) or empty, default to allowed=True with explicit rule summaries.
        """
        robots_url = self.build_robots_url(target_url)
        bot_list = list(ai_bots) if ai_bots is not None else list(DEFAULT_AI_BOTS)

        if raw_robots_txt is None or status_code >= 400 or not raw_robots_txt.strip():
            ai_rules = [
                AIBotRule(
                    bot_name=bot,
                    allowed=True,
                    directive="No robots.txt found (default allow)",
                )
                for bot in bot_list
            ]
            return ParsedRobotsPolicy(
                robots_url=robots_url,
                exists=False,
                raw_content="",
                target_allowed=True,
                crawl_delay_sec=None,
                sitemap_urls=[],
                ai_bot_rules=ai_rules,
            )

        parser = RobotFileParser()
        lines = raw_robots_txt.splitlines()
        parser.parse(lines)

        target_allowed = self._evaluate_rfc9309_access(lines, self.user_agent, target_url)
        delay = parser.crawl_delay(self.user_agent) or parser.crawl_delay("*")
        crawl_delay_val = float(delay) if delay is not None else None

        sitemaps: List[str] = []
        for raw_line in lines:
            clean_line = raw_line.split("#", 1)[0].strip()
            if clean_line.lower().startswith("sitemap:"):
                sm_url = clean_line.split(":", 1)[1].strip()
                if sm_url and sm_url not in sitemaps:
                    sitemaps.append(sm_url)

        agent_directives = self._extract_agent_directives(lines)
        ai_rules: List[AIBotRule] = []
        for bot in bot_list:
            allowed_by_rfp = self._evaluate_rfc9309_access(lines, bot, target_url)
            bot_key = bot.lower()
            if bot_key in agent_directives:
                directive_summary = f"User-agent: {bot} -> {agent_directives[bot_key]}"
            elif "*" in agent_directives:
                directive_summary = f"Inherited User-agent: * ({agent_directives['*']})"
            else:
                directive_summary = "No disallow rule found"

            ai_rules.append(
                AIBotRule(
                    bot_name=bot,
                    allowed=allowed_by_rfp,
                    directive=directive_summary,
                )
            )

        return ParsedRobotsPolicy(
            robots_url=robots_url,
            exists=True,
            raw_content=raw_robots_txt,
            target_allowed=target_allowed,
            crawl_delay_sec=crawl_delay_val,
            sitemap_urls=sitemaps,
            ai_bot_rules=ai_rules,
        )

    @staticmethod
    def _evaluate_rfc9309_access(
        lines: Sequence[str], user_agent: str, target_url: str
    ) -> bool:
        """
        Evaluate robots.txt access per RFC 9309 §2.2.2 (longest matching path prefix wins;
        Allow wins ties of equal prefix length; specific user-agent group overrides wildcard '*').
        """
        path = urlparse(target_url).path or "/"
        ua_token = user_agent.split("/")[0].strip().lower()

        groups: Dict[str, List[ tuple[str, str] ]] = {}
        current_agents: List[str] = []
        seen_rule_in_group = False

        for raw_line in lines:
            line = raw_line.split("#", 1)[0].strip()
            if not line or ":" not in line:
                if not line:
                    current_agents = []
                    seen_rule_in_group = False
                continue
            key, val = line.split(":", 1)
            k_lower = key.strip().lower()
            v_clean = val.strip()

            if k_lower == "user-agent":
                if seen_rule_in_group:
                    current_agents = []
                    seen_rule_in_group = False
                agent_name = v_clean.lower()
                current_agents.append(agent_name)
                groups.setdefault(agent_name, [])
            elif k_lower in {"allow", "disallow"} and current_agents:
                seen_rule_in_group = True
                for agent in current_agents:
                    groups.setdefault(agent, []).append((k_lower, v_clean))

        active_rules = groups.get(ua_token) or groups.get(user_agent.lower()) or groups.get("*", [])
        if not active_rules:
            return True

        best_len = -1
        best_allowed = True
        for directive, pattern in active_rules:
            if not pattern:
                if directive == "disallow":
                    continue
                continue
            if path.startswith(pattern):
                pat_len = len(pattern)
                is_allow = directive == "allow"
                if pat_len > best_len or (pat_len == best_len and is_allow):
                    best_len = pat_len
                    best_allowed = is_allow

        return best_allowed

    @staticmethod
    def _extract_agent_directives(lines: Sequence[str]) -> Dict[str, str]:
        """Extract human-readable directive summary per User-agent block."""
        blocks: Dict[str, List[str]] = {}
        current_agents: List[str] = []

        for raw_line in lines:
            line = raw_line.split("#", 1)[0].strip()
            if not line or ":" not in line:
                if not line:
                    current_agents = []
                continue
            key, val = line.split(":", 1)
            k_lower = key.strip().lower()
            v_clean = val.strip()

            if k_lower == "user-agent":
                agent_name = v_clean.lower()
                current_agents.append(agent_name)
                blocks.setdefault(agent_name, [])
            elif k_lower in {"allow", "disallow"} and current_agents:
                rule_str = f"{key.strip().capitalize()}: {v_clean or '(empty)'}"
                for agent in current_agents:
                    blocks.setdefault(agent, []).append(rule_str)

        return {
            agent: "; ".join(rules) if rules else "Allow all"
            for agent, rules in blocks.items()
        }

    def grade_llms_txt(
        self,
        target_url: str,
        raw_llms_txt: Optional[str],
        status_code: int = 200,
    ) -> LlmsTxtGrade:
        """
        Evaluate /llms.txt existence and structural compliance with the llms.txt specification:
        1. H1 title (# Title) (+35 pts)
        2. Blockquote or summary description (> Summary or introductory paragraph) (+30 pts)
        3. Markdown links to key documentation/pages (- [Title](https://...)) (+35 pts)
        """
        llms_url = self.build_llms_txt_url(target_url)
        if raw_llms_txt is None or status_code >= 400 or not raw_llms_txt.strip():
            return LlmsTxtGrade(
                exists=False,
                url=llms_url,
                quality_score=0.0,
                has_title=False,
                has_summary=False,
                has_page_links=False,
                issues=["/llms.txt is missing or returned HTTP >= 400."],
            )

        text = raw_llms_txt.strip()
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]

        has_title = any(ln.startswith("# ") for ln in lines)
        has_summary = any(ln.startswith(">") for ln in lines) or (
            len(lines) >= 2 and any(len(ln.split()) >= 8 and not ln.startswith("#") for ln in lines)
        )
        markdown_links = re.findall(r"\[[^\]]+\]\((https?://[^\s)]+|/[^\s)]+)\)", text)
        has_page_links = len(markdown_links) >= 1

        score = 0.0
        issues: List[str] = []

        if has_title:
            score += 35.0
        else:
            issues.append("Missing top-level H1 markdown title ('# Brand or Site Name').")

        if has_summary:
            score += 30.0
        else:
            issues.append("Missing concise blockquote summary ('> Brief overview of site purpose').")

        if has_page_links:
            link_bonus = min(35.0, 20.0 + 3.0 * len(markdown_links))
            score += link_bonus
        else:
            issues.append("No markdown page links ('- [Page Title](https://...)') found in /llms.txt.")

        return LlmsTxtGrade(
            exists=True,
            url=llms_url,
            quality_score=round(min(100.0, score), 1),
            has_title=has_title,
            has_summary=has_summary,
            has_page_links=has_page_links,
            issues=issues,
        )

