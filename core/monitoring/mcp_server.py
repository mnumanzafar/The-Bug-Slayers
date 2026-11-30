"""
M21.5 Localhost Token-Protected MCP Server (V-68).

Exposes core engine capabilities as Model Context Protocol (MCP) tools:
- `audit_url`
- `discover_competitors`
- `get_visibility`
- `generate_fixpack`

Local-only by default (`127.0.0.1`), protected via bearer token comparison.
v2_modules_spec.md §21.5.
"""
from __future__ import annotations

import hmac
import secrets
from typing import Any, Callable, Dict, List, Optional
from uuid import uuid4

from contracts.core_schemas import PageData


class MCPAuthorizationError(PermissionError):
    """Raised when an MCP tool call is missing a valid bearer token or non-local."""


class LocalMCPServer:
    """
    Local-only, token-protected MCP server adapter exposing the 4 canonical tools:
    `audit_url`, `discover_competitors`, `get_visibility`, `generate_fixpack`.
    """

    ALLOWED_HOSTS = {"127.0.0.1", "localhost", "::1"}

    def __init__(
        self,
        auth_token: Optional[str] = None,
        bind_host: str = "127.0.0.1",
    ) -> None:
        if bind_host not in self.ALLOWED_HOSTS:
            raise ValueError(
                f"MCP server is local-only by default; got non-local host {bind_host!r}"
            )
        self.bind_host = bind_host
        self._auth_token = auth_token or secrets.token_urlsafe(24)
        self._tools: Dict[str, Callable[..., Dict[str, Any]]] = {
            "audit_url": self._tool_audit_url,
            "discover_competitors": self._tool_discover_competitors,
            "get_visibility": self._tool_get_visibility,
            "generate_fixpack": self._tool_generate_fixpack,
        }

    @property
    def auth_token(self) -> str:
        """Return active token (used by local clients to authenticate)."""
        return self._auth_token

    def verify_access(self, token: str, client_host: str = "127.0.0.1") -> bool:
        """Verify localhost origin and constant-time token match."""
        if client_host not in self.ALLOWED_HOSTS:
            raise MCPAuthorizationError(
                f"Rejected non-local MCP client host: {client_host!r}"
            )
        if not token or not hmac.compare_digest(token, self._auth_token):
            raise MCPAuthorizationError("Invalid or missing MCP bearer token.")
        return True

    def list_tools(self) -> List[Dict[str, Any]]:
        """Return MCP tool definitions."""
        return [
            {
                "name": "audit_url",
                "description": "Run technical SEO & GEO readiness audit on a target URL.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "target_url": {"type": "string"},
                        "topic": {"type": "string"},
                        "html": {"type": "string"},
                    },
                    "required": ["target_url", "topic"],
                },
            },
            {
                "name": "discover_competitors",
                "description": "Discover and classify competitors for a target URL and topic.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "target_url": {"type": "string"},
                        "topic": {"type": "string"},
                    },
                    "required": ["target_url", "topic"],
                },
            },
            {
                "name": "get_visibility",
                "description": "Retrieve AI Visibility metrics (SoM, CS, PWV) for a brand.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "brand_name": {"type": "string"},
                        "target_domain": {"type": "string"},
                        "topic": {"type": "string"},
                    },
                    "required": ["brand_name", "target_domain"],
                },
            },
            {
                "name": "generate_fixpack",
                "description": "Generate validated Fix Pack artifacts (JSON-LD, llms.txt, robots.txt).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "target_url": {"type": "string"},
                        "title": {"type": "string"},
                        "description": {"type": "string"},
                    },
                    "required": ["target_url", "title"],
                },
            },
        ]

    def call_tool(
        self,
        tool_name: str,
        arguments: Dict[str, Any],
        token: str,
        client_host: str = "127.0.0.1",
    ) -> Dict[str, Any]:
        """Authenticate and dispatch an MCP tool call."""
        self.verify_access(token=token, client_host=client_host)

        if tool_name not in self._tools:
            raise ValueError(f"Unknown MCP tool: {tool_name!r}")

        handler = self._tools[tool_name]
        return handler(**arguments)

    # ── Tool implementations ────────────────────────────────────────────

    def _tool_audit_url(
        self,
        target_url: str,
        topic: str,
        html: str = "<html><head><title>Sample</title></head><body><h1>Sample</h1><p>Content</p></body></html>",
    ) -> Dict[str, Any]:
        """Run technical SEO audit on provided HTML/URL."""
        from core.technical_seo.auditor import TechnicalSEOAuditor

        page = PageData(
            url=target_url,
            final_url=target_url,
            status_code=200,
            title=topic or "Sample Page",
            meta_description=f"Guide to {topic}",
            h1_tags=[topic or "Sample"],
            html_raw=html,
            clean_text=topic or "Sample content",
            word_count=len((topic or "Sample content").split()),
        )
        auditor = TechnicalSEOAuditor()
        report = auditor.audit_page(page=page)
        return {
            "tool": "audit_url",
            "target_url": target_url,
            "topic": topic,
            "overall_score": report.technical_seo_score,
            "checks_count": len(report.checks),
            "evidence_label": "Rule",
        }

    def _tool_discover_competitors(
        self,
        target_url: str,
        topic: str,
    ) -> Dict[str, Any]:
        """Plan competitor discovery queries and profile target."""
        from core.competitor_discovery.discovery_agent import CompetitorDiscoveryAgent

        page = PageData(
            url=target_url,
            final_url=target_url,
            status_code=200,
            title=topic,
            h1_tags=[topic],
            html_raw=f"<h1>{topic}</h1>",
            clean_text=topic,
            word_count=len(topic.split()),
        )
        queries = CompetitorDiscoveryAgent.plan_discovery_queries(
            topic=topic,
            target_page=page,
        )
        return {
            "tool": "discover_competitors",
            "target_url": target_url,
            "topic": topic,
            "planned_queries": queries,
            "evidence_label": "Simulated",
        }

    def _tool_get_visibility(
        self,
        brand_name: str,
        target_domain: str,
        topic: str = "SEO Audit",
    ) -> Dict[str, Any]:
        """Build prompt universe preview and visibility readiness summary."""
        from core.visibility_tracker.prompt_universe import PromptUniverseBuilder

        builder = PromptUniverseBuilder(min_prompts=10, max_prompts=50)
        universe = builder.build_universe(
            topic=topic,
            entities=[brand_name, target_domain],
        )
        return {
            "tool": "get_visibility",
            "brand_name": brand_name,
            "target_domain": target_domain,
            "prompt_count": len(universe.prompts),
            "version": universe.version,
            "evidence_label": "Simulated",
        }

    def _tool_generate_fixpack(
        self,
        target_url: str,
        title: str,
        description: str = "",
    ) -> Dict[str, Any]:
        """Generate validated Fix Pack artifacts using Module 17.3."""
        from core.optimization_lab.fix_pack import FixPackGenerator

        gen = FixPackGenerator()
        bundle = gen.generate_fixpack(
            job_id=uuid4(),
            page_url=target_url,
            page_title=title,
            page_description=description or f"{title} - Official Guide",
            topic=title,
        )
        return {
            "tool": "generate_fixpack",
            "target_url": target_url,
            "items_count": len(bundle.artifacts),
            "all_valid": bundle.all_validated,
            "artifacts": [item.artifact_type for item in bundle.artifacts],
            "evidence_label": "Rule",
        }
