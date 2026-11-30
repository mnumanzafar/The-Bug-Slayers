"""
M21.3 Ticket Exporter — GitHub Issues & Jira REST (V-66).

Auto-creates or prepares deduplicated GitHub Issues or Jira tickets with
problem statement, evidence summary, fix snippet, and acceptance test.
One ticket per grouped issue, deduplicated via SHA-256 key.

v2_modules_spec.md §21.3.
"""
from __future__ import annotations

import hashlib
import logging
from typing import Any, Dict, List, Optional, Sequence, Set

from contracts.v2_schemas import TicketExportItem

logger = logging.getLogger(__name__)


def _compute_ticket_key(title: str, problem_statement: str) -> str:
    """Deterministic deduplication key for a grouped issue."""
    normalized = f"{title.strip().lower()}::{problem_statement.strip().lower()}"
    digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:12]
    return f"TBS-{digest.upper()}"


class TicketExporter:
    """
    Deduplicates audit issues and exports them as GitHub Issues or Jira tickets.
    """

    def __init__(
        self,
        github_repo: str = "",
        github_token: str = "",
        jira_base_url: str = "",
        jira_project_key: str = "SEO",
        jira_email: str = "",
        jira_api_token: str = "",
    ) -> None:
        self.github_repo = github_repo
        self.github_token = github_token
        self.jira_base_url = jira_base_url.rstrip("/")
        self.jira_project_key = jira_project_key
        self.jira_email = jira_email
        self.jira_api_token = jira_api_token
        self._exported_keys: Set[str] = set()

    def build_deduplicated_tickets(
        self,
        raw_issues: Sequence[Dict[str, str]],
    ) -> List[TicketExportItem]:
        """
        Group and deduplicate raw issue dicts into `TicketExportItem` payloads.

        Each raw issue dict may contain:
        `title`, `problem_statement`, `evidence_summary`, `fix_snippet`,
        `acceptance_test`, `priority`.
        """
        deduped: List[TicketExportItem] = []

        for issue in raw_issues:
            title = issue.get("title", "Audit Finding").strip()
            problem = issue.get("problem_statement", "Issue detected during SEO/GEO audit.").strip()
            key = issue.get("ticket_key") or _compute_ticket_key(title, problem)

            if key in self._exported_keys:
                continue

            self._exported_keys.add(key)

            evidence = issue.get("evidence_summary", "Verified by deterministic rule check.").strip()
            fix = issue.get("fix_snippet", "Apply recommended structural fix.").strip()
            acceptance = issue.get(
                "acceptance_test",
                "Re-run audit check and verify status is PASS.",
            ).strip()
            priority = issue.get("priority", "Medium").strip()

            deduped.append(
                TicketExportItem(
                    ticket_key=key,
                    title=title,
                    problem_statement=problem,
                    evidence_summary=evidence,
                    fix_snippet=fix,
                    acceptance_test=acceptance,
                    priority=priority,
                )
            )

        return deduped

    @staticmethod
    def format_markdown_body(ticket: TicketExportItem) -> str:
        """Render a ticket item as structured Markdown for GitHub/Jira."""
        return (
            f"### Problem Statement\n{ticket.problem_statement}\n\n"
            f"### Evidence\n{ticket.evidence_summary}\n\n"
            f"### Fix Snippet\n```\n{ticket.fix_snippet}\n```\n\n"
            f"### Acceptance Test\n- [ ] {ticket.acceptance_test}\n\n"
            f"**Deduplication Key:** `{ticket.ticket_key}` | **Priority:** `{ticket.priority}`"
        )

    def export_to_github(
        self,
        tickets: Sequence[TicketExportItem],
    ) -> List[Dict[str, Any]]:
        """
        Export tickets to GitHub Issues API (`POST /repos/{owner}/{repo}/issues`).
        When credentials are not configured, returns dry-run payloads.
        """
        results: List[Dict[str, Any]] = []

        for ticket in tickets:
            body = self.format_markdown_body(ticket)
            payload = {
                "title": f"[{ticket.ticket_key}] {ticket.title}",
                "body": body,
                "labels": ["seo-audit", f"priority:{ticket.priority.lower()}"],
            }

            if not (self.github_repo and self.github_token):
                results.append(
                    {
                        "ticket_key": ticket.ticket_key,
                        "provider": "github",
                        "status": "dry_run",
                        "payload": payload,
                    }
                )
                continue

            try:
                import httpx

                url = f"https://api.github.com/repos/{self.github_repo}/issues"
                headers = {
                    "Authorization": f"Bearer {self.github_token}",
                    "Accept": "application/vnd.github+json",
                }
                resp = httpx.post(url, json=payload, headers=headers, timeout=10.0)
                if resp.status_code in (200, 201):
                    data = resp.json()
                    results.append(
                        {
                            "ticket_key": ticket.ticket_key,
                            "provider": "github",
                            "status": "created",
                            "issue_url": data.get("html_url", ""),
                        }
                    )
                else:
                    results.append(
                        {
                            "ticket_key": ticket.ticket_key,
                            "provider": "github",
                            "status": "error",
                            "code": resp.status_code,
                        }
                    )
            except Exception as exc:
                logger.error("GitHub issue export failed for %s: %s", ticket.ticket_key, exc)
                results.append(
                    {
                        "ticket_key": ticket.ticket_key,
                        "provider": "github",
                        "status": "error",
                        "error": str(exc),
                    }
                )

        return results

    def export_to_jira(
        self,
        tickets: Sequence[TicketExportItem],
    ) -> List[Dict[str, Any]]:
        """
        Export tickets to Jira REST API (`/rest/api/2/issue`).
        When credentials are not configured, returns dry-run payloads.
        """
        results: List[Dict[str, Any]] = []

        for ticket in tickets:
            body = self.format_markdown_body(ticket)
            payload = {
                "fields": {
                    "project": {"key": self.jira_project_key},
                    "summary": f"[{ticket.ticket_key}] {ticket.title}",
                    "description": body,
                    "issuetype": {"name": "Task"},
                }
            }

            if not (self.jira_base_url and self.jira_email and self.jira_api_token):
                results.append(
                    {
                        "ticket_key": ticket.ticket_key,
                        "provider": "jira",
                        "status": "dry_run",
                        "payload": payload,
                    }
                )
                continue

            try:
                import httpx

                url = f"{self.jira_base_url}/rest/api/2/issue"
                resp = httpx.post(
                    url,
                    json=payload,
                    auth=(self.jira_email, self.jira_api_token),
                    timeout=10.0,
                )
                if resp.status_code in (200, 201):
                    data = resp.json()
                    results.append(
                        {
                            "ticket_key": ticket.ticket_key,
                            "provider": "jira",
                            "status": "created",
                            "jira_key": data.get("key", ""),
                        }
                    )
                else:
                    results.append(
                        {
                            "ticket_key": ticket.ticket_key,
                            "provider": "jira",
                            "status": "error",
                            "code": resp.status_code,
                        }
                    )
            except Exception as exc:
                logger.error("Jira issue export failed for %s: %s", ticket.ticket_key, exc)
                results.append(
                    {
                        "ticket_key": ticket.ticket_key,
                        "provider": "jira",
                        "status": "error",
                        "error": str(exc),
                    }
                )

        return results

