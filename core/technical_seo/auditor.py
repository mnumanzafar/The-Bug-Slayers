"""
Module 1 (B-01): Technical SEO, AEO & GEO Readiness Engine.
Runs 20 deterministic rule-based checks across 5 optimization layers:
  - SEO (Checks 01-10): Title, Meta Description, H1 count, Heading Hierarchy, Canonical,
                        Meta Robots, HTTPS, Response Time, Word Count, Image Alt Text
  - SXO (Checks 11-13): Hero vs Below-Fold Lazy Loading, Viewport Meta, Content Scannability
  - AEO (Checks 14-16): Schema.org Property Completeness (V-29), FAQ/HowTo/QAPage Schema,
                        Direct-Answer / BLUF Opening Structure
  - GEO (Checks 17-18): AI Bot robots.txt Access (GPTBot, Google-Extended, PerplexityBot,
                        ClaudeBot, Bytespider, CCBot, Applebot-Extended), /llms.txt Quality
  - AIO (Checks 19-20): Cross-Element Consistency (Title <-> H1 <-> Meta <-> Schema) & @id
                        Entity Graph, Internal Link Anchor Quality & E-E-A-T Trust Pages
"""
from __future__ import annotations

import re
from typing import List, Optional, Sequence
from uuid import uuid4

from bs4 import BeautifulSoup

from contracts.common import CheckStatus, EvidenceLabel
from contracts.core_schemas import (
    AIBotRule,
    ContentChunk,
    LlmsTxtGrade,
    PageData,
    TechnicalCheckItem,
    TechnicalSEOResult,
)
from core.chunker.chunk_features import extract_chunk_features_1_to_20
from core.crawler.canonical import normalize_url
from core.crawler.robots_checker import DEFAULT_AI_BOTS, RobotsTxtChecker
from core.technical_seo.consistency_checker import (
    ConsistencyAnalysis,
    InternalLinkAnalysis,
    evaluate_cross_page_consistency,
    evaluate_internal_link_quality,
)
from core.technical_seo.schema_validator import SchemaOrgValidator, SchemaValidationSummary


class TechnicalSEOAuditor:
    """
    Executes the 20-point deterministic Technical SEO, AEO, GEO, AIO & SXO audit on a PageData instance.
    """

    def __init__(
        self,
        schema_validator: Optional[SchemaOrgValidator] = None,
        robots_checker: Optional[RobotsTxtChecker] = None,
    ) -> None:
        self.schema_validator = schema_validator or SchemaOrgValidator()
        self.robots_checker = robots_checker or RobotsTxtChecker()

    def audit_page(
        self,
        page: PageData,
        chunks: Optional[Sequence[ContentChunk]] = None,
        robots_txt_content: Optional[str] = None,
        llms_txt_content: Optional[str] = None,
        ai_bot_rules: Optional[List[AIBotRule]] = None,
        llms_txt_grade: Optional[LlmsTxtGrade] = None,
    ) -> TechnicalSEOResult:
        """
        Run all 20 deterministic checks and return a validated TechnicalSEOResult.
        """
        target_url = page.final_url or page.url
        job_id = page.job_id or uuid4()

        # Resolve AI bot rules
        if ai_bot_rules is not None:
            resolved_bot_rules = list(ai_bot_rules)
        elif robots_txt_content is not None:
            policy = self.robots_checker.parse_robots_txt(
                target_url=target_url,
                raw_robots_txt=robots_txt_content,
                status_code=200,
            )
            resolved_bot_rules = policy.ai_bot_rules
        else:
            resolved_bot_rules = [
                AIBotRule(
                    bot_name=bot,
                    allowed=True,
                    directive="No disallow rule found",
                )
                for bot in DEFAULT_AI_BOTS
            ]

        # Resolve /llms.txt grade
        if llms_txt_grade is not None:
            resolved_llms_grade = llms_txt_grade
        else:
            resolved_llms_grade = self.robots_checker.grade_llms_txt(
                target_url=target_url,
                raw_llms_txt=llms_txt_content,
                status_code=200 if (llms_txt_content and llms_txt_content.strip()) else 404,
            )

        # Validate Schema.org JSON-LD blocks (V-29)
        schema_summary = self.schema_validator.validate(page.schema_org)
        faq_or_aeo_schema = bool(
            schema_summary.faq_schema_present
            or schema_summary.howto_schema_present
            or schema_summary.qapage_schema_present
        )

        # Evaluate Cross-Page / Cross-Element consistency
        consistency_report = evaluate_cross_page_consistency(
            title=page.title,
            h1_tags=page.h1_tags,
            meta_description=page.meta_description,
            schema_headlines=schema_summary.headlines_and_names,
        )

        # Evaluate Internal Link Quality & E-E-A-T Trust Pages
        link_report = evaluate_internal_link_quality(
            internal_link_items=page.internal_link_items,
            internal_links=page.internal_links,
        )

        # Compute Scannability, Entity Clarity, and Direct-Answer Opening scores
        scannability_score, entity_clarity_score, direct_answer_opening_score = (
            self._compute_content_layer_metrics(page, chunks)
        )
        if schema_summary.has_id_graph_linking:
            entity_clarity_score = min(1.0, round(entity_clarity_score * 0.75 + 0.25, 4))
        elif schema_summary.detected_types:
            entity_clarity_score = min(1.0, round(entity_clarity_score * 0.85 + 0.15, 4))

        checks: List[TechnicalCheckItem] = [
            self._check_01_title(page),
            self._check_02_meta_description(page),
            self._check_03_single_h1(page),
            self._check_04_heading_hierarchy(page),
            self._check_05_canonical_url(page),
            self._check_06_meta_robots(page),
            self._check_07_https_security(page),
            self._check_08_response_latency(page),
            self._check_09_word_count_depth(page),
            self._check_10_image_alt_coverage(page),
            self._check_11_image_lazy_loading(page),
            self._check_12_mobile_viewport(page),
            self._check_13_scannability(scannability_score),
            self._check_14_schema_completeness(schema_summary),
            self._check_15_faq_howto_schema(schema_summary, faq_or_aeo_schema),
            self._check_16_direct_answer_opening(direct_answer_opening_score),
            self._check_17_ai_bot_access(resolved_bot_rules),
            self._check_18_llms_txt(resolved_llms_grade),
            self._check_19_cross_element_consistency(consistency_report),
            self._check_20_internal_links_and_trust(link_report),
        ]

        total_weight = sum(c.severity_weight for c in checks)
        earned_weight = 0.0
        passed_count = 0
        for c in checks:
            if c.status == CheckStatus.PASS:
                earned_weight += c.severity_weight
                passed_count += 1
            elif c.status == CheckStatus.WARN:
                earned_weight += 0.5 * c.severity_weight
            elif c.status == CheckStatus.INFO:
                earned_weight += c.severity_weight
                passed_count += 1

        technical_seo_score = round((earned_weight / max(total_weight, 1e-6)) * 100.0, 2)

        return TechnicalSEOResult(
            job_id=job_id,
            page_id=page.page_id,
            url=target_url,
            technical_seo_score=technical_seo_score,
            passed_checks=passed_count,
            total_checks=len(checks),
            checks=checks,
            ai_bot_rules=resolved_bot_rules,
            llms_txt=resolved_llms_grade,
            faq_schema_present=faq_or_aeo_schema,
            cross_page_consistency_score=consistency_report.consistency_score,
            internal_link_quality_score=link_report.quality_score,
            entity_clarity_score=entity_clarity_score,
            scannability_score=scannability_score,
            schema_types_detected=schema_summary.detected_types,
            evidence_label=EvidenceLabel.RULE,
        )

    def _compute_content_layer_metrics(
        self,
        page: PageData,
        chunks: Optional[Sequence[ContentChunk]],
    ) -> tuple[float, float, float]:
        """
        Return (scannability_score, entity_clarity_score, direct_answer_opening_score) in [0, 1].
        """
        if chunks:
            scannabilities = [c.features.scannability_score for c in chunks]
            entity_clarities = [c.features.entity_clarity for c in chunks]
            opening = chunks[0].features.direct_answer_score
            return (
                round(min(1.0, max(0.0, sum(scannabilities) / len(scannabilities))), 4),
                round(min(1.0, max(0.0, sum(entity_clarities) / len(entity_clarities))), 4),
                round(min(1.0, max(0.0, opening)), 4),
            )

        clean_text = page.clean_text or ""
        has_list = bool(re.search(r"(?m)^\s*(?:[-*•]|\d+\.)\s+", clean_text)) or ("<ul" in page.html_raw.lower() or "<ol" in page.html_raw.lower())
        has_table = ("|" in clean_text and "---" in clean_text) or ("<table" in page.html_raw.lower())
        has_code = ("```" in clean_text) or ("<code" in page.html_raw.lower())
        h1_primary = page.h1_tags[0] if page.h1_tags else page.title
        heading_depth = 1 if page.h1_tags else (2 if page.h2_tags else 0)

        features = extract_chunk_features_1_to_20(
            chunk_text=clean_text,
            heading_text=h1_primary,
            heading_depth=heading_depth,
            heading_path=h1_primary,
            position_ratio=0.0,
            has_list=has_list,
            has_table=has_table,
            has_code=has_code,
            link_count=len(page.internal_links) + len(page.external_links),
            topic=h1_primary or page.title,
        )
        return (
            round(min(1.0, max(0.0, features.scannability_score)), 4),
            round(min(1.0, max(0.0, features.entity_clarity)), 4),
            round(min(1.0, max(0.0, features.direct_answer_score)), 4),
        )

    # -------------------------------------------------------------------------
    # Individual 20 Checks
    # -------------------------------------------------------------------------

    def _check_01_title(self, page: PageData) -> TechnicalCheckItem:
        title = (page.title or "").strip()
        length = len(title)
        if not title:
            return TechnicalCheckItem(
                check_id="SEO-01",
                name="Title Tag Presence & Optimal Length",
                category="SEO",
                status=CheckStatus.FAIL,
                value_summary="Missing <title> tag (0 chars)",
                fix_recommendation="Add a descriptive <title> tag between 30 and 60 characters containing the primary topic and brand.",
                severity_weight=1.5,
            )
        if 30 <= length <= 60:
            return TechnicalCheckItem(
                check_id="SEO-01",
                name="Title Tag Presence & Optimal Length",
                category="SEO",
                status=CheckStatus.PASS,
                value_summary=f"Optimal title length ({length} chars)",
                fix_recommendation=None,
                severity_weight=1.5,
            )
        return TechnicalCheckItem(
            check_id="SEO-01",
            name="Title Tag Presence & Optimal Length",
            category="SEO",
            status=CheckStatus.WARN,
            value_summary=f"Suboptimal title length ({length} chars; target 30-60)",
            fix_recommendation=(
                "Expand the <title> tag to at least 30 characters for topical clarity."
                if length < 30
                else "Trim the <title> tag to <= 60 characters to prevent SERP truncation."
            ),
            severity_weight=1.5,
        )

    def _check_02_meta_description(self, page: PageData) -> TechnicalCheckItem:
        desc = (page.meta_description or "").strip()
        length = len(desc)
        if not desc:
            return TechnicalCheckItem(
                check_id="SEO-02",
                name="Meta Description Presence & Optimal Length",
                category="SEO",
                status=CheckStatus.FAIL,
                value_summary="Missing meta description (0 chars)",
                fix_recommendation="Add a <meta name=\"description\"> tag between 120 and 160 characters summarizing the page's core answer.",
                severity_weight=1.2,
            )
        if 120 <= length <= 160:
            return TechnicalCheckItem(
                check_id="SEO-02",
                name="Meta Description Presence & Optimal Length",
                category="SEO",
                status=CheckStatus.PASS,
                value_summary=f"Optimal meta description length ({length} chars)",
                fix_recommendation=None,
                severity_weight=1.2,
            )
        return TechnicalCheckItem(
            check_id="SEO-02",
            name="Meta Description Presence & Optimal Length",
            category="SEO",
            status=CheckStatus.WARN,
            value_summary=f"Meta description length is {length} chars (target 120-160)",
            fix_recommendation=(
                "Expand the meta description to 120-160 characters to maximize SERP snippet coverage."
                if length < 120
                else "Shorten the meta description to <= 160 characters to avoid ellipsis truncation."
            ),
            severity_weight=1.2,
        )

    def _check_03_single_h1(self, page: PageData) -> TechnicalCheckItem:
        h1_nodes = [h.strip() for h in page.h1_tags if h and h.strip()]
        count = len(h1_nodes)
        if count == 1:
            return TechnicalCheckItem(
                check_id="SEO-03",
                name="Single Primary H1 Heading",
                category="SEO",
                status=CheckStatus.PASS,
                value_summary=f"Exactly 1 H1 present ('{h1_nodes[0][:50]}')",
                fix_recommendation=None,
                severity_weight=1.4,
            )
        if count == 0:
            return TechnicalCheckItem(
                check_id="SEO-03",
                name="Single Primary H1 Heading",
                category="SEO",
                status=CheckStatus.FAIL,
                value_summary="No <h1> heading found on page",
                fix_recommendation="Add a single primary <h1> heading that clearly states the page's main topic.",
                severity_weight=1.4,
            )
        return TechnicalCheckItem(
            check_id="SEO-03",
            name="Single Primary H1 Heading",
            category="SEO",
            status=CheckStatus.WARN,
            value_summary=f"Multiple <h1> headings found ({count} H1 tags)",
            fix_recommendation="Consolidate into a single <h1> tag and demote secondary top-level headings to <h2>.",
            severity_weight=1.4,
        )

    def _check_04_heading_hierarchy(self, page: PageData) -> TechnicalCheckItem:
        levels: List[int] = []
        if page.html_raw:
            soup = BeautifulSoup(page.html_raw, "lxml")
            for tag in soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6"]):
                if tag.get_text(strip=True):
                    levels.append(int(tag.name[1]))
        else:
            if page.h1_tags:
                levels.extend([1] * len(page.h1_tags))
            if page.h2_tags:
                levels.extend([2] * len(page.h2_tags))
            if page.h3_tags:
                levels.extend([3] * len(page.h3_tags))

        if not levels:
            return TechnicalCheckItem(
                check_id="SEO-04",
                name="Logical Heading Hierarchy (H1 -> H2 -> H3)",
                category="SEO",
                status=CheckStatus.FAIL,
                value_summary="No headings (H1-H6) detected",
                fix_recommendation="Structure content with an H1 followed by H2 and H3 subheadings without skipping levels.",
                severity_weight=1.2,
            )

        skipped_transitions: List[str] = []
        if levels[0] > 1:
            skipped_transitions.append(f"Starts at H{levels[0]} instead of H1")
        for prev, curr in zip(levels, levels[1:]):
            if curr > prev + 1:
                skipped_transitions.append(f"H{prev}->H{curr}")

        if not skipped_transitions:
            return TechnicalCheckItem(
                check_id="SEO-04",
                name="Logical Heading Hierarchy (H1 -> H2 -> H3)",
                category="SEO",
                status=CheckStatus.PASS,
                value_summary=f"Clean heading tree across {len(levels)} headings",
                fix_recommendation=None,
                severity_weight=1.2,
            )
        return TechnicalCheckItem(
            check_id="SEO-04",
            name="Logical Heading Hierarchy (H1 -> H2 -> H3)",
            category="SEO",
            status=CheckStatus.WARN,
            value_summary=f"Heading level jumps detected: {', '.join(skipped_transitions[:4])}",
            fix_recommendation="Ensure headings follow sequential nesting (H1 -> H2 -> H3) so heading-aware RAG chunkers preserve hierarchy.",
            severity_weight=1.2,
        )

    def _check_05_canonical_url(self, page: PageData) -> TechnicalCheckItem:
        if not page.canonical_url:
            return TechnicalCheckItem(
                check_id="SEO-05",
                name="Canonical URL Tag Hygiene",
                category="SEO",
                status=CheckStatus.FAIL,
                value_summary="Missing <link rel=\"canonical\"> tag",
                fix_recommendation="Add a self-referencing <link rel=\"canonical\" href=\"...\"> tag in <head>.",
                severity_weight=1.2,
            )
        norm_page = normalize_url(page.final_url or page.url)
        norm_canon = normalize_url(page.canonical_url)
        if norm_page == norm_canon:
            return TechnicalCheckItem(
                check_id="SEO-05",
                name="Canonical URL Tag Hygiene",
                category="SEO",
                status=CheckStatus.PASS,
                value_summary=f"Self-referencing canonical verified ({norm_canon})",
                fix_recommendation=None,
                severity_weight=1.2,
            )
        return TechnicalCheckItem(
            check_id="SEO-05",
            name="Canonical URL Tag Hygiene",
            category="SEO",
            status=CheckStatus.WARN,
            value_summary=f"Canonical points to a different URL ({page.canonical_url})",
            fix_recommendation="Verify whether this page is intentionally canonicalized elsewhere; if not, set canonical to its own normalized URL.",
            severity_weight=1.2,
        )

    def _check_06_meta_robots(self, page: PageData) -> TechnicalCheckItem:
        directives = (page.meta_robots or "index, follow").lower()
        if page.html_raw:
            soup = BeautifulSoup(page.html_raw, "lxml")
            robots_meta = soup.find("meta", attrs={"name": lambda v: bool(v and v.lower() == "robots")})
            if robots_meta and robots_meta.get("content"):
                directives = f"{directives}, {str(robots_meta['content']).lower()}"

        if "noindex" in directives:
            return TechnicalCheckItem(
                check_id="SEO-06",
                name="Robots Indexability & Meta Directives",
                category="SEO",
                status=CheckStatus.FAIL,
                value_summary=f"Meta robots contains 'noindex' ({directives})",
                fix_recommendation="Remove 'noindex' from <meta name=\"robots\"> so search and AI engines can index the page.",
                severity_weight=1.5,
            )
        if "nofollow" in directives or "nosnippet" in directives:
            return TechnicalCheckItem(
                check_id="SEO-06",
                name="Robots Indexability & Meta Directives",
                category="SEO",
                status=CheckStatus.WARN,
                value_summary=f"Restrictive meta robots directive ({directives})",
                fix_recommendation="Remove 'nofollow' / 'nosnippet' so AI engines can extract snippets and follow citations.",
                severity_weight=1.5,
            )
        return TechnicalCheckItem(
            check_id="SEO-06",
            name="Robots Indexability & Meta Directives",
            category="SEO",
            status=CheckStatus.PASS,
            value_summary="Indexable and snippet-eligible",
            fix_recommendation=None,
            severity_weight=1.5,
        )

    def _check_07_https_security(self, page: PageData) -> TechnicalCheckItem:
        target = page.final_url or page.url
        if page.has_https and target.lower().startswith("https://"):
            return TechnicalCheckItem(
                check_id="SEO-07",
                name="HTTPS Transport Security",
                category="SEO",
                status=CheckStatus.PASS,
                value_summary="Served over HTTPS",
                fix_recommendation=None,
                severity_weight=1.0,
            )
        return TechnicalCheckItem(
            check_id="SEO-07",
            name="HTTPS Transport Security",
            category="SEO",
            status=CheckStatus.FAIL,
            value_summary=f"Insecure protocol detected ({target[:25]})",
            fix_recommendation="Enforce HTTPS with TLS 1.2/1.3 and permanent 301 redirects from HTTP to HTTPS.",
            severity_weight=1.0,
        )

    def _check_08_response_latency(self, page: PageData) -> TechnicalCheckItem:
        ms = float(page.response_time_ms)
        if ms <= 1000.0:
            return TechnicalCheckItem(
                check_id="SEO-08",
                name="Server Response Time (TTFB / Fetch Latency)",
                category="SEO",
                status=CheckStatus.PASS,
                value_summary=f"Fast server response ({ms:.0f} ms <= 1000 ms)",
                fix_recommendation=None,
                severity_weight=1.0,
            )
        if ms <= 2500.0:
            return TechnicalCheckItem(
                check_id="SEO-08",
                name="Server Response Time (TTFB / Fetch Latency)",
                category="SEO",
                status=CheckStatus.WARN,
                value_summary=f"Moderate response latency ({ms:.0f} ms; target <= 1000 ms)",
                fix_recommendation="Enable CDN edge caching and optimize server-side rendering to bring response time below 1000 ms.",
                severity_weight=1.0,
            )
        return TechnicalCheckItem(
            check_id="SEO-08",
            name="Server Response Time (TTFB / Fetch Latency)",
            category="SEO",
            status=CheckStatus.FAIL,
            value_summary=f"Slow response latency ({ms:.0f} ms > 2500 ms)",
            fix_recommendation="Reduce TTFB below 1000 ms; AI answer-engine crawlers enforce strict fetch timeouts (~2000 ms).",
            severity_weight=1.0,
        )

    def _check_09_word_count_depth(self, page: PageData) -> TechnicalCheckItem:
        wc = page.word_count
        if wc >= 300:
            return TechnicalCheckItem(
                check_id="SEO-09",
                name="Substantive Content Word Count",
                category="SEO",
                status=CheckStatus.PASS,
                value_summary=f"Sufficient content depth ({wc} words)",
                fix_recommendation=None,
                severity_weight=1.3,
            )
        if wc >= 150:
            return TechnicalCheckItem(
                check_id="SEO-09",
                name="Substantive Content Word Count",
                category="SEO",
                status=CheckStatus.WARN,
                value_summary=f"Thin content warning ({wc} words; recommended >= 300)",
                fix_recommendation="Expand topical coverage to at least 300 words with concrete definitions, facts, and examples.",
                severity_weight=1.3,
            )
        return TechnicalCheckItem(
            check_id="SEO-09",
            name="Substantive Content Word Count",
            category="SEO",
            status=CheckStatus.FAIL,
            value_summary=f"Critically thin content ({wc} words < 150)",
            fix_recommendation="Provide comprehensive body copy (>= 300 words) or ensure content is server-side rendered if relying on client JS.",
            severity_weight=1.3,
        )

    def _check_10_image_alt_coverage(self, page: PageData) -> TechnicalCheckItem:
        images = page.images
        if not images:
            return TechnicalCheckItem(
                check_id="SEO-10",
                name="Image Alt Attribute Accessibility & Multimodal Readiness",
                category="SEO",
                status=CheckStatus.PASS,
                value_summary="No content images lacking alt attributes",
                fix_recommendation=None,
                severity_weight=1.0,
            )
        with_alt = sum(1 for img in images if (img.alt or "").strip())
        ratio = with_alt / len(images)
        if ratio >= 0.90:
            return TechnicalCheckItem(
                check_id="SEO-10",
                name="Image Alt Attribute Accessibility & Multimodal Readiness",
                category="SEO",
                status=CheckStatus.PASS,
                value_summary=f"{with_alt}/{len(images)} images ({ratio * 100:.0f}%) have descriptive alt text",
                fix_recommendation=None,
                severity_weight=1.0,
            )
        if ratio >= 0.50:
            return TechnicalCheckItem(
                check_id="SEO-10",
                name="Image Alt Attribute Accessibility & Multimodal Readiness",
                category="SEO",
                status=CheckStatus.WARN,
                value_summary=f"Only {with_alt}/{len(images)} images ({ratio * 100:.0f}%) have alt text",
                fix_recommendation="Add descriptive alt attributes to all informative images to support accessibility and multimodal JEV indexing.",
                severity_weight=1.0,
            )
        return TechnicalCheckItem(
            check_id="SEO-10",
            name="Image Alt Attribute Accessibility & Multimodal Readiness",
            category="SEO",
            status=CheckStatus.FAIL,
            value_summary=f"Missing alt text on {len(images) - with_alt}/{len(images)} images",
            fix_recommendation="Add descriptive alt text to every informative image so visual entities align with text embeddings.",
            severity_weight=1.0,
        )

    def _check_11_image_lazy_loading(self, page: PageData) -> TechnicalCheckItem:
        images = page.images
        if not images:
            return TechnicalCheckItem(
                check_id="SXO-11",
                name="Hero vs Below-the-Fold Image Lazy-Loading Hygiene",
                category="SXO",
                status=CheckStatus.PASS,
                value_summary="No image lazy-loading conflicts detected",
                fix_recommendation=None,
                severity_weight=0.9,
            )
        hero = images[0]
        hero_lazy = (hero.loading or "").lower() == "lazy"
        below_fold = images[1:]
        below_fold_lazy_ratio = (
            sum(1 for img in below_fold if (img.loading or "").lower() == "lazy") / len(below_fold)
            if below_fold
            else 1.0
        )
        if not hero_lazy and below_fold_lazy_ratio >= 0.50:
            return TechnicalCheckItem(
                check_id="SXO-11",
                name="Hero vs Below-the-Fold Image Lazy-Loading Hygiene",
                category="SXO",
                status=CheckStatus.PASS,
                value_summary="Hero image eager-loaded; below-fold images properly configured",
                fix_recommendation=None,
                severity_weight=0.9,
            )
        issues: List[str] = []
        if hero_lazy:
            issues.append("Hero/LCP image uses loading='lazy' (hurts LCP)")
        if below_fold and below_fold_lazy_ratio < 0.50:
            issues.append("Below-the-fold images lack loading='lazy'")
        return TechnicalCheckItem(
            check_id="SXO-11",
            name="Hero vs Below-the-Fold Image Lazy-Loading Hygiene",
            category="SXO",
            status=CheckStatus.WARN,
            value_summary="; ".join(issues),
            fix_recommendation="Remove loading='lazy' from the first above-the-fold hero image and add loading='lazy' to below-the-fold images.",
            severity_weight=0.9,
        )

    def _check_12_mobile_viewport(self, page: PageData) -> TechnicalCheckItem:
        if not page.html_raw:
            return TechnicalCheckItem(
                check_id="SXO-12",
                name="Mobile Viewport Configuration",
                category="SXO",
                status=CheckStatus.WARN,
                value_summary="Raw HTML unavailable to verify <meta name='viewport'>",
                fix_recommendation="Ensure <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"> is present in <head>.",
                severity_weight=1.0,
            )
        soup = BeautifulSoup(page.html_raw, "lxml")
        viewport = soup.find("meta", attrs={"name": lambda v: bool(v and v.lower() == "viewport")})
        if viewport and viewport.get("content") and "width=device-width" in str(viewport["content"]).lower():
            return TechnicalCheckItem(
                check_id="SXO-12",
                name="Mobile Viewport Configuration",
                category="SXO",
                status=CheckStatus.PASS,
                value_summary=f"Responsive viewport configured ({viewport['content']})",
                fix_recommendation=None,
                severity_weight=1.0,
            )
        return TechnicalCheckItem(
            check_id="SXO-12",
            name="Mobile Viewport Configuration",
            category="SXO",
            status=CheckStatus.FAIL,
            value_summary="Missing responsive <meta name='viewport'> tag",
            fix_recommendation="Add <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"> to <head>.",
            severity_weight=1.0,
        )

    def _check_13_scannability(self, scannability_score: float) -> TechnicalCheckItem:
        if scannability_score >= 0.60:
            return TechnicalCheckItem(
                check_id="SXO-13",
                name="Content Scannability (Paragraph Brevity, Lists & Subheadings)",
                category="SXO",
                status=CheckStatus.PASS,
                value_summary=f"High scannability score ({scannability_score:.2f})",
                fix_recommendation=None,
                severity_weight=1.1,
            )
        if scannability_score >= 0.35:
            return TechnicalCheckItem(
                check_id="SXO-13",
                name="Content Scannability (Paragraph Brevity, Lists & Subheadings)",
                category="SXO",
                status=CheckStatus.WARN,
                value_summary=f"Moderate scannability ({scannability_score:.2f}; target >= 0.60)",
                fix_recommendation="Break walls of text into 40-120 word paragraphs, add bullet/numbered lists, and insert H2/H3 subheadings every 150-250 words.",
                severity_weight=1.1,
            )
        return TechnicalCheckItem(
            check_id="SXO-13",
            name="Content Scannability (Paragraph Brevity, Lists & Subheadings)",
            category="SXO",
            status=CheckStatus.FAIL,
            value_summary=f"Low scannability ({scannability_score:.2f} < 0.35)",
            fix_recommendation="Restructure dense prose into concise paragraphs, structured lists/tables, and descriptive H2/H3 subheadings.",
            severity_weight=1.1,
        )

    def _check_14_schema_completeness(
        self, schema_summary: SchemaValidationSummary
    ) -> TechnicalCheckItem:
        if not schema_summary.detected_types:
            return TechnicalCheckItem(
                check_id="AEO-14",
                name="Schema.org JSON-LD Presence & Property Completeness (V-29)",
                category="AEO",
                status=CheckStatus.FAIL,
                value_summary="No Schema.org JSON-LD blocks detected",
                fix_recommendation="Add valid JSON-LD structured data (e.g., Article, Product, SoftwareApplication, Organization) with all required properties.",
                severity_weight=1.5,
            )
        if schema_summary.completeness_score >= 0.80:
            return TechnicalCheckItem(
                check_id="AEO-14",
                name="Schema.org JSON-LD Presence & Property Completeness (V-29)",
                category="AEO",
                status=CheckStatus.PASS,
                value_summary=(
                    f"Detected {', '.join(schema_summary.detected_types)} "
                    f"(completeness {schema_summary.completeness_score * 100:.0f}%)"
                ),
                fix_recommendation=None,
                severity_weight=1.5,
            )
        missing_summary = "; ".join(schema_summary.issues[:2]) if schema_summary.issues else "Missing recommended properties"
        return TechnicalCheckItem(
            check_id="AEO-14",
            name="Schema.org JSON-LD Presence & Property Completeness (V-29)",
            category="AEO",
            status=CheckStatus.WARN,
            value_summary=(
                f"Incomplete Schema.org ({schema_summary.completeness_score * 100:.0f}%): {missing_summary}"
            ),
            fix_recommendation=f"Populate missing Schema.org properties: {missing_summary}",
            severity_weight=1.5,
        )

    def _check_15_faq_howto_schema(
        self, schema_summary: SchemaValidationSummary, faq_or_aeo_schema: bool
    ) -> TechnicalCheckItem:
        if faq_or_aeo_schema and schema_summary.aeo_schema_valid:
            return TechnicalCheckItem(
                check_id="AEO-15",
                name="Direct-Answer Schema (FAQPage / HowTo / QAPage)",
                category="AEO",
                status=CheckStatus.PASS,
                value_summary="Valid direct-answer schema (FAQPage/HowTo/QAPage) present",
                fix_recommendation=None,
                severity_weight=1.2,
            )
        if faq_or_aeo_schema:
            return TechnicalCheckItem(
                check_id="AEO-15",
                name="Direct-Answer Schema (FAQPage / HowTo / QAPage)",
                category="AEO",
                status=CheckStatus.WARN,
                value_summary="FAQPage/HowTo present but missing required Question/Answer fields",
                fix_recommendation="Ensure FAQPage mainEntity items include both 'name' and 'acceptedAnswer.text'.",
                severity_weight=1.2,
            )
        return TechnicalCheckItem(
            check_id="AEO-15",
            name="Direct-Answer Schema (FAQPage / HowTo / QAPage)",
            category="AEO",
            status=CheckStatus.WARN,
            value_summary="No FAQPage, HowTo, or QAPage JSON-LD schema found",
            fix_recommendation="Add FAQPage or HowTo JSON-LD markup for key user questions to increase direct answer-engine extraction.",
            severity_weight=1.2,
        )

    def _check_16_direct_answer_opening(self, opening_score: float) -> TechnicalCheckItem:
        if opening_score >= 0.60:
            return TechnicalCheckItem(
                check_id="AEO-16",
                name="BLUF / Answer-First Opening Structure",
                category="AEO",
                status=CheckStatus.PASS,
                value_summary=f"Strong answer-first opening (BLUF score {opening_score:.2f})",
                fix_recommendation=None,
                severity_weight=1.4,
            )
        if opening_score >= 0.35:
            return TechnicalCheckItem(
                check_id="AEO-16",
                name="BLUF / Answer-First Opening Structure",
                category="AEO",
                status=CheckStatus.WARN,
                value_summary=f"Moderate answer-first opening (BLUF score {opening_score:.2f}; target >= 0.60)",
                fix_recommendation="Lead the opening section with a concise 40-60 word direct definition or conclusion before background context.",
                severity_weight=1.4,
            )
        return TechnicalCheckItem(
            check_id="AEO-16",
            name="BLUF / Answer-First Opening Structure",
            category="AEO",
            status=CheckStatus.FAIL,
            value_summary=f"Weak answer-first opening (BLUF score {opening_score:.2f} < 0.35)",
            fix_recommendation="Rewrite the first paragraph under H1/H2 using Bottom-Line-Up-Front (BLUF) definitional phrasing ('X is...').",
            severity_weight=1.4,
        )

    def _check_17_ai_bot_access(self, ai_bot_rules: Sequence[AIBotRule]) -> TechnicalCheckItem:
        if not ai_bot_rules:
            return TechnicalCheckItem(
                check_id="GEO-17",
                name="AI Crawler Access (GPTBot, Google-Extended, PerplexityBot, ClaudeBot)",
                category="GEO",
                status=CheckStatus.PASS,
                value_summary="All tracked AI crawlers allowed",
                fix_recommendation=None,
                severity_weight=1.6,
            )
        blocked = [r.bot_name for r in ai_bot_rules if not r.allowed]
        if not blocked:
            return TechnicalCheckItem(
                check_id="GEO-17",
                name="AI Crawler Access (GPTBot, Google-Extended, PerplexityBot, ClaudeBot)",
                category="GEO",
                status=CheckStatus.PASS,
                value_summary=f"All {len(ai_bot_rules)} AI crawlers allowed in robots.txt",
                fix_recommendation=None,
                severity_weight=1.6,
            )
        if len(blocked) < len(ai_bot_rules):
            return TechnicalCheckItem(
                check_id="GEO-17",
                name="AI Crawler Access (GPTBot, Google-Extended, PerplexityBot, ClaudeBot)",
                category="GEO",
                status=CheckStatus.WARN,
                value_summary=f"Partially blocked AI bots: {', '.join(blocked)}",
                fix_recommendation=f"Allow {', '.join(blocked)} in robots.txt if you want citations in ChatGPT, Perplexity, Claude, and Google AI Overviews.",
                severity_weight=1.6,
            )
        return TechnicalCheckItem(
            check_id="GEO-17",
            name="AI Crawler Access (GPTBot, Google-Extended, PerplexityBot, ClaudeBot)",
            category="GEO",
            status=CheckStatus.FAIL,
            value_summary=f"All tracked AI crawlers blocked ({', '.join(blocked)})",
            fix_recommendation="Remove blanket Disallow rules for GPTBot, PerplexityBot, ClaudeBot, and Google-Extended in robots.txt.",
            severity_weight=1.6,
        )

    def _check_18_llms_txt(self, llms_txt: LlmsTxtGrade) -> TechnicalCheckItem:
        if llms_txt.exists and llms_txt.quality_score >= 70.0:
            return TechnicalCheckItem(
                check_id="GEO-18",
                name="/llms.txt Machine-Readable AI Manifest",
                category="GEO",
                status=CheckStatus.PASS,
                value_summary=f"/llms.txt present with quality score {llms_txt.quality_score:.0f}/100",
                fix_recommendation=None,
                severity_weight=1.1,
            )
        if llms_txt.exists:
            return TechnicalCheckItem(
                check_id="GEO-18",
                name="/llms.txt Machine-Readable AI Manifest",
                category="GEO",
                status=CheckStatus.WARN,
                value_summary=f"/llms.txt exists but incomplete ({llms_txt.quality_score:.0f}/100)",
                fix_recommendation="Add an H1 title, blockquote summary, and canonical markdown links to /llms.txt.",
                severity_weight=1.1,
            )
        return TechnicalCheckItem(
            check_id="GEO-18",
            name="/llms.txt Machine-Readable AI Manifest",
            category="GEO",
            status=CheckStatus.WARN,
            value_summary="/llms.txt missing at domain root",
            fix_recommendation="Publish a /llms.txt file at the root domain with an H1 brand header, summary, and curated markdown links for LLM ingestion.",
            severity_weight=1.1,
        )

    def _check_19_cross_element_consistency(
        self, consistency_report: ConsistencyAnalysis
    ) -> TechnicalCheckItem:
        score = consistency_report.consistency_score
        if score >= 0.55 and not consistency_report.mismatches:
            return TechnicalCheckItem(
                check_id="AIO-19",
                name="Cross-Element Entity Consistency (Title <-> H1 <-> Meta <-> Schema)",
                category="AIO",
                status=CheckStatus.PASS,
                value_summary=f"Strong topical alignment across page signals ({score:.2f})",
                fix_recommendation=None,
                severity_weight=1.3,
            )
        if score >= 0.30:
            issue_str = (
                "; ".join(consistency_report.mismatches[:2])
                if consistency_report.mismatches
                else "Moderate entity drift across signals"
            )
            return TechnicalCheckItem(
                check_id="AIO-19",
                name="Cross-Element Entity Consistency (Title <-> H1 <-> Meta <-> Schema)",
                category="AIO",
                status=CheckStatus.WARN,
                value_summary=f"Consistency score {score:.2f}: {issue_str}",
                fix_recommendation="Align primary entity names and core keywords across <title>, <h1>, meta description, and Schema.org headline/@id.",
                severity_weight=1.3,
            )
        return TechnicalCheckItem(
            check_id="AIO-19",
            name="Cross-Element Entity Consistency (Title <-> H1 <-> Meta <-> Schema)",
            category="AIO",
            status=CheckStatus.FAIL,
            value_summary=f"Severe signal mismatch across Title/H1/Meta/Schema ({score:.2f})",
            fix_recommendation="Ensure <title>, <h1>, meta description, and JSON-LD headline describe the exact same primary entity and topic.",
            severity_weight=1.3,
        )

    def _check_20_internal_links_and_trust(
        self, link_report: InternalLinkAnalysis
    ) -> TechnicalCheckItem:
        score = link_report.quality_score
        if score >= 0.70 and len(link_report.trust_pages_detected) >= 1:
            return TechnicalCheckItem(
                check_id="AIO-20",
                name="Internal Link Anchor Quality & E-E-A-T Trust Pages",
                category="AIO",
                status=CheckStatus.PASS,
                value_summary=(
                    f"{link_report.descriptive_anchors_count}/{link_report.total_internal_links} descriptive anchors & "
                    f"trust links ({', '.join(link_report.trust_pages_detected[:4])})"
                ),
                fix_recommendation=None,
                severity_weight=1.2,
            )
        if score >= 0.40:
            return TechnicalCheckItem(
                check_id="AIO-20",
                name="Internal Link Anchor Quality & E-E-A-T Trust Pages",
                category="AIO",
                status=CheckStatus.WARN,
                value_summary=f"Link quality score {score:.2f} ({link_report.generic_or_empty_anchors_count} generic anchors)",
                fix_recommendation="Replace generic 'click here'/'read more' anchors with descriptive topic phrases and link to /about, /contact, and /privacy.",
                severity_weight=1.2,
            )
        return TechnicalCheckItem(
            check_id="AIO-20",
            name="Internal Link Anchor Quality & E-E-A-T Trust Pages",
            category="AIO",
            status=CheckStatus.FAIL,
            value_summary=f"Weak internal linking & missing E-E-A-T trust pages (score {score:.2f})",
            fix_recommendation="Add descriptive internal links and visible links to /about, /contact, /privacy, and /terms to establish E-E-A-T entity trust.",
            severity_weight=1.2,
        )
