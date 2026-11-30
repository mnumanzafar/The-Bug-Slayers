"""
Application configuration and environment loader for The Bug Slayers v2.1.
Loads settings from environment variables and optional .env files with zero-cost local defaults.
"""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _parse_dotenv(dotenv_path: Path) -> Dict[str, str]:
    """Parse a simple KEY=VALUE .env file without overwriting existing process env vars."""
    values: Dict[str, str] = {}
    if not dotenv_path.exists() or not dotenv_path.is_file():
        return values

    for raw_line in dotenv_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, raw_val = line.split("=", 1)
        key = key.strip()
        val = raw_val.strip()
        if (val.startswith('"') and val.endswith('"')) or (
            val.startswith("'") and val.endswith("'")
        ):
            val = val[1:-1]
        if key:
            values[key] = val
    return values


def _env_bool(raw: str, default: bool) -> bool:
    if not raw:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _env_int(raw: str, default: int) -> int:
    if not raw:
        return default
    try:
        return int(raw.strip())
    except ValueError:
        return default


def _env_float(raw: str, default: float) -> float:
    if not raw:
        return default
    try:
        return float(raw.strip())
    except ValueError:
        return default


class AppSettings(BaseModel):
    """Typed, immutable runtime configuration across core/ and backend/."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    # Application & Server
    app_name: str = Field(default="The Bug Slayers — AI SEO & GEO Audit Platform")
    app_version: str = Field(default="2.1.0")
    app_env: str = Field(default="development")
    api_host: str = Field(default="127.0.0.1")
    api_port: int = Field(default=8000, ge=1, le=65535)
    frontend_url: str = Field(default="http://localhost:5173")
    default_owner_id: str = Field(default="local", min_length=1, max_length=128)

    # Storage & Persistence (Local-First)
    sqlite_db_path: str = Field(default="./data/storage/audit_history.db")
    sqlite_wal_mode: bool = Field(default=True)
    sqlite_busy_timeout_ms: int = Field(default=30000, ge=1000, le=300000)
    chroma_persist_dir: str = Field(default="./data/storage/chromadb")
    cache_dir: str = Field(default="./data/cache")
    artifacts_dir: str = Field(default="./data/artifacts")

    # Cache Policies (architecture.md §5)
    url_cache_ttl_seconds: int = Field(default=7 * 24 * 3600, ge=60)
    llm_cache_ttl_seconds: int = Field(default=30 * 24 * 3600, ge=60)
    retrieval_lru_maxsize: int = Field(default=512, ge=16, le=65536)

    # Crawler & Security (F-07)
    crawl_user_agent: str = Field(
        default="TheBugSlayersAuditBot/2.1 (+https://github.com/the-bug-slayers/seo-geo-audit)"
    )
    crawl_rate_limit_rps: float = Field(default=1.0, gt=0.0, le=50.0)
    crawl_timeout_sec: int = Field(default=10, ge=1, le=120)
    crawl_max_retries: int = Field(default=3, ge=0, le=10)
    crawl_max_response_bytes: int = Field(default=5_242_880, ge=1024)
    crawl_max_redirects: int = Field(default=5, ge=0, le=20)
    crawl_max_site_pages: int = Field(default=100, ge=1, le=1000)
    playwright_headless: bool = Field(default=True)
    ssrf_protection_enabled: bool = Field(default=True)

    # Embeddings & JEV Engine (V-16b)
    embedding_model: str = Field(default="BAAI/bge-small-en-v1.5")
    multilingual_embedding_model: str = Field(
        default="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    )
    reranker_model: str = Field(default="BAAI/bge-reranker-base")
    onnx_int8_enabled: bool = Field(default=True)
    jev_enabled: bool = Field(default=True)
    jev_alpha: float = Field(default=0.70, ge=0.0, le=1.0)
    jev_beta: float = Field(default=0.20, ge=0.0, le=1.0)
    jev_gamma: float = Field(default=0.10, ge=0.0, le=1.0)
    jev_delta: float = Field(default=0.25, ge=0.0, le=1.0)
    jev_mrl_dims: List[int] = Field(default_factory=lambda: [64, 128, 256, 384])

    # LLM Provider Registry (F-06 — Optional BYOK + Ollama Local)
    default_llm_provider: str = Field(default="ollama")
    ollama_base_url: str = Field(default="http://localhost:11434")
    ollama_model: str = Field(default="llama3.2:3b")
    gemini_api_key: str = Field(default="")
    gemini_model: str = Field(default="gemini-1.5-flash")
    openai_api_key: str = Field(default="")
    openai_model: str = Field(default="gpt-4o-mini")
    anthropic_api_key: str = Field(default="")
    anthropic_model: str = Field(default="claude-3-5-haiku-latest")
    perplexity_api_key: str = Field(default="")
    perplexity_model: str = Field(default="sonar")

    # Search, PSI, GSC, & Integrations
    serpapi_api_key: str = Field(default="")
    bing_search_api_key: str = Field(default="")
    brave_search_api_key: str = Field(default="")
    pagespeed_api_key: str = Field(default="")
    gsc_client_secrets_file: str = Field(default="")
    ga4_enabled: bool = Field(default=False)
    slack_webhook_url: str = Field(default="")
    smtp_host: str = Field(default="")
    smtp_port: int = Field(default=587, ge=1, le=65535)
    smtp_user: str = Field(default="")
    smtp_password: str = Field(default="")
    github_token: str = Field(default="")
    jira_base_url: str = Field(default="")
    jira_api_token: str = Field(default="")
    mcp_local_token: str = Field(default="local-dev-mcp-token-change-me")

    @field_validator("jev_mrl_dims")
    @classmethod
    def _validate_mrl_dims(cls, dims: List[int]) -> List[int]:
        if not dims:
            raise ValueError("jev_mrl_dims cannot be empty.")
        if any(d <= 0 for d in dims):
            raise ValueError("All MRL dimensions must be positive integers.")
        return sorted(set(dims))

    @classmethod
    def from_env(cls, dotenv_path: Optional[Path] = None) -> "AppSettings":
        """Load configuration from OS environment variables with fallback to .env file."""
        file_vars = _parse_dotenv(dotenv_path or Path(".env"))

        def get_val(key: str, default: str = "") -> str:
            return os.environ.get(key, file_vars.get(key, default))

        raw_dims = get_val("JEV_MRL_DIMS", "64,128,256,384")
        parsed_dims = [
            int(item.strip())
            for item in raw_dims.split(",")
            if item.strip().isdigit()
        ] or [64, 128, 256, 384]

        return cls(
            app_name=get_val("APP_NAME", "The Bug Slayers — AI SEO & GEO Audit Platform"),
            app_version=get_val("APP_VERSION", "2.1.0"),
            app_env=get_val("APP_ENV", "development"),
            api_host=get_val("API_HOST", "127.0.0.1"),
            api_port=_env_int(get_val("API_PORT"), 8000),
            frontend_url=get_val("FRONTEND_URL", "http://localhost:5173"),
            default_owner_id=get_val("DEFAULT_OWNER_ID", "local") or "local",
            sqlite_db_path=get_val("SQLITE_DB_PATH", "./data/storage/audit_history.db"),
            sqlite_wal_mode=_env_bool(get_val("SQLITE_WAL_MODE"), True),
            sqlite_busy_timeout_ms=_env_int(get_val("SQLITE_BUSY_TIMEOUT_MS"), 30000),
            chroma_persist_dir=get_val("CHROMA_PERSIST_DIR", "./data/storage/chromadb"),
            cache_dir=get_val("CACHE_DIR", "./data/cache"),
            artifacts_dir=get_val("ARTIFACTS_DIR", "./data/artifacts"),
            url_cache_ttl_seconds=_env_int(get_val("URL_CACHE_TTL_SECONDS"), 7 * 24 * 3600),
            llm_cache_ttl_seconds=_env_int(get_val("LLM_CACHE_TTL_SECONDS"), 30 * 24 * 3600),
            retrieval_lru_maxsize=_env_int(get_val("RETRIEVAL_LRU_MAXSIZE"), 512),
            crawl_user_agent=get_val(
                "CRAWL_USER_AGENT",
                "TheBugSlayersAuditBot/2.1 (+https://github.com/the-bug-slayers/seo-geo-audit)",
            ),
            crawl_rate_limit_rps=_env_float(get_val("CRAWL_RATE_LIMIT_RPS"), 1.0),
            crawl_timeout_sec=_env_int(get_val("CRAWL_TIMEOUT_SEC"), 10),
            crawl_max_retries=_env_int(get_val("CRAWL_MAX_RETRIES"), 3),
            crawl_max_response_bytes=_env_int(get_val("CRAWL_MAX_RESPONSE_BYTES"), 5_242_880),
            crawl_max_redirects=_env_int(get_val("CRAWL_MAX_REDIRECTS"), 5),
            crawl_max_site_pages=_env_int(get_val("CRAWL_MAX_SITE_PAGES"), 100),
            playwright_headless=_env_bool(get_val("PLAYWRIGHT_HEADLESS"), True),
            ssrf_protection_enabled=_env_bool(get_val("SSRF_PROTECTION_ENABLED"), True),
            embedding_model=get_val("EMBEDDING_MODEL", "BAAI/bge-small-en-v1.5"),
            multilingual_embedding_model=get_val(
                "MULTILINGUAL_EMBEDDING_MODEL",
                "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
            ),
            reranker_model=get_val("RERANKER_MODEL", "BAAI/bge-reranker-base"),
            onnx_int8_enabled=_env_bool(get_val("ONNX_INT8_ENABLED"), True),
            jev_enabled=_env_bool(get_val("JEV_ENABLED"), True),
            jev_alpha=_env_float(get_val("JEV_ALPHA"), 0.70),
            jev_beta=_env_float(get_val("JEV_BETA"), 0.20),
            jev_gamma=_env_float(get_val("JEV_GAMMA"), 0.10),
            jev_delta=_env_float(get_val("JEV_DELTA"), 0.25),
            jev_mrl_dims=parsed_dims,
            default_llm_provider=get_val("DEFAULT_LLM_PROVIDER", "ollama"),
            ollama_base_url=get_val("OLLAMA_BASE_URL", "http://localhost:11434"),
            ollama_model=get_val("OLLAMA_MODEL", "llama3.2:3b"),
            gemini_api_key=get_val("GEMINI_API_KEY", ""),
            gemini_model=get_val("GEMINI_MODEL", "gemini-1.5-flash"),
            openai_api_key=get_val("OPENAI_API_KEY", ""),
            openai_model=get_val("OPENAI_MODEL", "gpt-4o-mini"),
            anthropic_api_key=get_val("ANTHROPIC_API_KEY", ""),
            anthropic_model=get_val("ANTHROPIC_MODEL", "claude-3-5-haiku-latest"),
            perplexity_api_key=get_val("PERPLEXITY_API_KEY", ""),
            perplexity_model=get_val("PERPLEXITY_MODEL", "sonar"),
            serpapi_api_key=get_val("SERPAPI_API_KEY", ""),
            bing_search_api_key=get_val("BING_SEARCH_API_KEY", ""),
            brave_search_api_key=get_val("BRAVE_SEARCH_API_KEY", ""),
            pagespeed_api_key=get_val("PAGESPEED_API_KEY", ""),
            gsc_client_secrets_file=get_val("GSC_CLIENT_SECRETS_FILE", ""),
            ga4_enabled=_env_bool(get_val("GA4_ENABLED"), False),
            slack_webhook_url=get_val("SLACK_WEBHOOK_URL", ""),
            smtp_host=get_val("SMTP_HOST", ""),
            smtp_port=_env_int(get_val("SMTP_PORT"), 587),
            smtp_user=get_val("SMTP_USER", ""),
            smtp_password=get_val("SMTP_PASSWORD", ""),
            github_token=get_val("GITHUB_TOKEN", ""),
            jira_base_url=get_val("JIRA_BASE_URL", ""),
            jira_api_token=get_val("JIRA_API_TOKEN", ""),
            mcp_local_token=get_val("MCP_LOCAL_TOKEN", "local-dev-mcp-token-change-me"),
        )


@lru_cache(maxsize=1)
def get_settings() -> AppSettings:
    """Return cached singleton AppSettings instance."""
    return AppSettings.from_env()

