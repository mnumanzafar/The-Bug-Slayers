"""Re-exports crawl and technical SEO schemas from `contracts` (architecture.md §3.0)."""
from contracts.core_schemas import (
    AIBotRule,
    ChunkFeatures28,
    ContentChunk,
    ImageInfo,
    InternalLinkItem,
    LlmsTxtGrade,
    PageData,
    TechnicalCheckItem,
    TechnicalSEOResult,
)
from contracts.v2_schemas import (
    RedirectChainItem,
    RenderDiffBlock,
    RenderParitySchema,
    SiteCheckResult,
    SiteGraphSchema,
    SiteHealthResult,
    SiteLinkEdge,
    SitePageNode,
)

__all__ = [
    "AIBotRule",
    "ChunkFeatures28",
    "ContentChunk",
    "ImageInfo",
    "InternalLinkItem",
    "LlmsTxtGrade",
    "PageData",
    "RedirectChainItem",
    "RenderDiffBlock",
    "RenderParitySchema",
    "SiteCheckResult",
    "SiteGraphSchema",
    "SiteHealthResult",
    "SiteLinkEdge",
    "SitePageNode",
    "TechnicalCheckItem",
    "TechnicalSEOResult",
]

