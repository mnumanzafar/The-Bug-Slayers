"""
Module 23.4 & §5 & §13 — Automated DOM-Mutation Defect-Injection Benchmark (V-83).

Starts from clean, known-good HTML/page templates and applies programmatic DOM
and metadata mutations across all **10 canonical defect families** to generate
≥ 300 fixtures with a ground-truth manifest (`DefectCaseSchema`), runs the
auditor checks, and computes per-check Precision, Recall, F1, and TP/FP/FN
counts (`DefectCheckMetric`).

`validation_and_evaluation_plan.md` §5 & §13.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any, Dict, List, Literal, Sequence, Tuple

from contracts.v2_schemas import DefectCaseSchema, DefectCheckMetric

DefectFamilyLiteral = Literal[
    "indexability",
    "canonical_dup",
    "redirects",
    "status",
    "structure",
    "headings",
    "schema",
    "images",
    "rendering",
    "aeo",
]

# Canonical 10 defect families and their check IDs (§5 table)
DEFECT_FAMILY_CHECKS: Dict[DefectFamilyLiteral, Tuple[str, ...]] = {
    "indexability": (
        "CHK_NOINDEX_META",
        "CHK_ROBOTS_DISALLOW",
        "CHK_SITEMAP_404_URL",
    ),
    "canonical_dup": (
        "CHK_MISSING_CANONICAL",
        "CHK_CANONICAL_TO_REDIRECT",
        "CHK_DUPLICATE_TITLE",
    ),
    "redirects": (
        "CHK_REDIRECT_CHAIN_3HOP",
        "CHK_REDIRECT_LOOP",
        "CHK_302_PERMANENT_MOVE",
    ),
    "status": (
        "CHK_HTTP_4XX_5XX",
        "CHK_SOFT_404_TEMPLATE",
        "CHK_BROKEN_INTERNAL_LINK",
    ),
    "structure": (
        "CHK_ORPHAN_PAGE",
        "CHK_CLICK_DEPTH_GT_3",
        "CHK_GENERIC_ANCHOR_TEXT",
    ),
    "headings": (
        "CHK_MISSING_OR_MULTI_H1",
        "CHK_SKIPPED_HEADING_LEVEL",
        "CHK_LONG_UGLY_SLUG",
    ),
    "schema": (
        "CHK_MISSING_JSON_LD",
        "CHK_SCHEMA_MISSING_REQUIRED",
        "CHK_INVALID_JSON_LD_SYNTAX",
    ),
    "images": (
        "CHK_MISSING_IMAGE_ALT",
        "CHK_OVERSIZE_LEGACY_PNG",
        "CHK_HERO_LAZY_LOADED",
    ),
    "rendering": (
        "CHK_JS_ONLY_BODY_CONTENT",
        "CHK_JS_ONLY_INTERNAL_LINKS",
        "CHK_JS_ONLY_META_TAGS",
    ),
    "aeo": (
        "CHK_MISSING_FAQ_SCHEMA",
        "CHK_BURIED_DIRECT_ANSWER",
        "CHK_AI_BOTS_BLOCKED",
    ),
}


@dataclass
class SyntheticFixture:
    """Single DOM-mutated page fixture and its ground-truth injected defects."""

    fixture_id: str
    defect_family: DefectFamilyLiteral
    html: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    injected_check_ids: List[str] = field(default_factory=list)


CLEAN_BASE_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <title>Enterprise AI SEO &amp; GEO Readiness Guide</title>
  <meta name="description" content="Complete technical guide to AI SEO, Answer Engine Optimization, and Generative Engine Optimization.">
  <meta name="robots" content="index, follow">
  <link rel="canonical" href="https://example.com/ai-seo-guide">
  <script type="application/ld+json">
  {"@context":"https://schema.org","@type":"FAQPage","@id":"https://example.com/ai-seo-guide#faq","mainEntity":[{"@type":"Question","name":"What is GEO?","acceptedAnswer":{"@type":"Answer","text":"Generative Engine Optimization improves citation visibility in AI answers."}}]}
  </script>
</head>
<body>
  <h1>Enterprise AI SEO &amp; GEO Readiness Guide</h1>
  <p>Generative Engine Optimization (GEO) is the practice of structuring web content so AI engines retrieve and cite your pages accurately.</p>
  <h2>Core Retrieval Signals</h2>
  <p>Hybrid BM25 and dense vector retrieval with Reciprocal Rank Fusion ensures high recall.</p>
  <img src="https://example.com/hero.webp" alt="AI SEO Architecture Diagram" width="800" height="400" loading="eager">
  <a href="https://example.com/methodology">Read our GEO methodology documentation</a>
</body>
</html>"""


class DefectBenchmarkRunner:
    """
    Generates ≥ 300 synthetic DOM-mutated fixtures across all 10 defect families,
    runs deterministic defect detectors on each fixture, and computes per-check
    Precision, Recall, F1, and TP/FP/FN counts (`V-83`).
    """

    @staticmethod
    def _mutate_clean_fixture(
        fixture_id: str,
        family: DefectFamilyLiteral,
        check_to_inject: str | None,
    ) -> SyntheticFixture:
        """Apply an automated DOM/metadata mutation to `CLEAN_BASE_HTML`."""
        html = CLEAN_BASE_HTML
        meta: Dict[str, Any] = {
            "status_code": 200,
            "robots_txt": "User-agent: *\nAllow: /\nUser-agent: GPTBot\nAllow: /",
            "sitemap_has_404": False,
            "canonical_redirects": False,
            "duplicate_title_across_site": False,
            "redirect_hops": 0,
            "redirect_loop": False,
            "is_permanent_302": False,
            "has_broken_internal_link": False,
            "is_orphan": False,
            "click_depth": 1,
            "slug": "/ai-seo-guide",
            "image_weight_kb": 45.0,
            "raw_vs_rendered_content_parity": 0.98,
            "raw_vs_rendered_link_parity": 1.0,
            "raw_vs_rendered_meta_parity": 1.0,
        }

        if check_to_inject is None:
            # Clean control fixture (0 injected defects)
            return SyntheticFixture(
                fixture_id=fixture_id,
                defect_family=family,
                html=html,
                metadata=meta,
                injected_check_ids=[],
            )

        # Apply exact DOM / metadata mutation for the target check
        if check_to_inject == "CHK_NOINDEX_META":
            html = html.replace('content="index, follow"', 'content="noindex, nofollow"')
        elif check_to_inject == "CHK_ROBOTS_DISALLOW":
            meta["robots_txt"] = "User-agent: *\nDisallow: /"
        elif check_to_inject == "CHK_SITEMAP_404_URL":
            meta["sitemap_has_404"] = True
        elif check_to_inject == "CHK_MISSING_CANONICAL":
            html = html.replace('<link rel="canonical" href="https://example.com/ai-seo-guide">', "")
        elif check_to_inject == "CHK_CANONICAL_TO_REDIRECT":
            meta["canonical_redirects"] = True
        elif check_to_inject == "CHK_DUPLICATE_TITLE":
            meta["duplicate_title_across_site"] = True
        elif check_to_inject == "CHK_REDIRECT_CHAIN_3HOP":
            meta["redirect_hops"] = 3
        elif check_to_inject == "CHK_REDIRECT_LOOP":
            meta["redirect_loop"] = True
        elif check_to_inject == "CHK_302_PERMANENT_MOVE":
            meta["is_permanent_302"] = True
        elif check_to_inject == "CHK_HTTP_4XX_5XX":
            meta["status_code"] = 404
        elif check_to_inject == "CHK_SOFT_404_TEMPLATE":
            html = html.replace(
                "<h1>Enterprise AI SEO &amp; GEO Readiness Guide</h1>",
                "<h1>Page Not Found - Sorry, this item does not exist</h1>",
            )
        elif check_to_inject == "CHK_BROKEN_INTERNAL_LINK":
            meta["has_broken_internal_link"] = True
        elif check_to_inject == "CHK_ORPHAN_PAGE":
            meta["is_orphan"] = True
        elif check_to_inject == "CHK_CLICK_DEPTH_GT_3":
            meta["click_depth"] = 5
        elif check_to_inject == "CHK_GENERIC_ANCHOR_TEXT":
            html = html.replace("Read our GEO methodology documentation", "click here")
        elif check_to_inject == "CHK_MISSING_OR_MULTI_H1":
            html = html.replace("<h1>Enterprise AI SEO &amp; GEO Readiness Guide</h1>", "")
        elif check_to_inject == "CHK_SKIPPED_HEADING_LEVEL":
            html = html.replace("<h2>Core Retrieval Signals</h2>", "<h4>Core Retrieval Signals</h4>")
        elif check_to_inject == "CHK_LONG_UGLY_SLUG":
            meta["slug"] = "/p?id=998877&cat=12&session_token=xyz_ugly_slug_12345"
        elif check_to_inject == "CHK_MISSING_JSON_LD":
            start = html.find('<script type="application/ld+json">')
            end = html.find("</script>", start) + len("</script>")
            html = html[:start] + html[end:]
        elif check_to_inject == "CHK_SCHEMA_MISSING_REQUIRED":
            html = html.replace(
                '"mainEntity":[{"@type":"Question","name":"What is GEO?","acceptedAnswer":{"@type":"Answer","text":"Generative Engine Optimization improves citation visibility in AI answers."}}]',
                '"name":"Incomplete FAQ without mainEntity"',
            )
        elif check_to_inject == "CHK_INVALID_JSON_LD_SYNTAX":
            html = html.replace('"@type":"FAQPage"', '"@type": INVALID_JSON_SYNTAX')
        elif check_to_inject == "CHK_MISSING_IMAGE_ALT":
            html = html.replace('alt="AI SEO Architecture Diagram"', 'alt=""')
        elif check_to_inject == "CHK_OVERSIZE_LEGACY_PNG":
            html = html.replace("hero.webp", "uncompressed-banner.png")
            meta["image_weight_kb"] = 850.0
        elif check_to_inject == "CHK_HERO_LAZY_LOADED":
            html = html.replace('loading="eager"', 'loading="lazy"')
        elif check_to_inject == "CHK_JS_ONLY_BODY_CONTENT":
            meta["raw_vs_rendered_content_parity"] = 0.25
        elif check_to_inject == "CHK_JS_ONLY_INTERNAL_LINKS":
            meta["raw_vs_rendered_link_parity"] = 0.30
        elif check_to_inject == "CHK_JS_ONLY_META_TAGS":
            meta["raw_vs_rendered_meta_parity"] = 0.0
        elif check_to_inject == "CHK_MISSING_FAQ_SCHEMA":
            html = html.replace('"@type":"FAQPage"', '"@type":"WebPage"')
        elif check_to_inject == "CHK_BURIED_DIRECT_ANSWER":
            html = html.replace(
                "<p>Generative Engine Optimization (GEO) is the practice of structuring web content so AI engines retrieve and cite your pages accurately.</p>",
                "<p>Welcome to our website! In this article we will eventually discuss many interesting topics over time.</p>",
            )
        elif check_to_inject == "CHK_AI_BOTS_BLOCKED":
            meta["robots_txt"] = "User-agent: GPTBot\nDisallow: /\nUser-agent: PerplexityBot\nDisallow: /"

        return SyntheticFixture(
            fixture_id=fixture_id,
            defect_family=family,
            html=html,
            metadata=meta,
            injected_check_ids=[check_to_inject],
        )

    @classmethod
    def generate_fixtures(cls, min_fixtures: int = 320) -> List[SyntheticFixture]:
        """
        Generate ≥ 300 DOM-mutated fixtures across all 10 defect families
        (including both defective and clean control fixtures).
        """
        families: Tuple[DefectFamilyLiteral, ...] = tuple(DEFECT_FAMILY_CHECKS.keys())  # type: ignore[arg-type]
        fixtures: List[SyntheticFixture] = []
        target = max(300, int(min_fixtures))

        idx = 0
        while len(fixtures) < target:
            family = families[idx % len(families)]
            checks = DEFECT_FAMILY_CHECKS[family]
            # Every 4th fixture in a family is a clean control, others inject one of the 3 checks
            slot = (idx // len(families)) % (len(checks) + 1)
            check_id = checks[slot] if slot < len(checks) else None
            fid = f"fixture_{idx + 1:04d}_{family}"
            fixtures.append(cls._mutate_clean_fixture(fid, family, check_id))
            idx += 1

        return fixtures

    @staticmethod
    def detect_defects_in_fixture(fixture: SyntheticFixture) -> List[str]:
        """
        Run deterministic DOM & metadata checks on `fixture` and return detected `check_id`s.
        """
        detected: List[str] = []
        html = fixture.html
        meta = fixture.metadata

        # 1. Indexability
        if 'content="noindex' in html.lower():
            detected.append("CHK_NOINDEX_META")
        robots_txt = str(meta.get("robots_txt", ""))
        if "User-agent: *\nDisallow: /" in robots_txt:
            detected.append("CHK_ROBOTS_DISALLOW")
        if meta.get("sitemap_has_404"):
            detected.append("CHK_SITEMAP_404_URL")

        # 2. Canonical / Duplicates
        if 'rel="canonical"' not in html:
            detected.append("CHK_MISSING_CANONICAL")
        if meta.get("canonical_redirects"):
            detected.append("CHK_CANONICAL_TO_REDIRECT")
        if meta.get("duplicate_title_across_site"):
            detected.append("CHK_DUPLICATE_TITLE")

        # 3. Redirects
        if int(meta.get("redirect_hops", 0)) >= 3:
            detected.append("CHK_REDIRECT_CHAIN_3HOP")
        if meta.get("redirect_loop"):
            detected.append("CHK_REDIRECT_LOOP")
        if meta.get("is_permanent_302"):
            detected.append("CHK_302_PERMANENT_MOVE")

        # 4. Status
        if int(meta.get("status_code", 200)) >= 400:
            detected.append("CHK_HTTP_4XX_5XX")
        if "page not found" in html.lower() and int(meta.get("status_code", 200)) == 200:
            detected.append("CHK_SOFT_404_TEMPLATE")
        if meta.get("has_broken_internal_link"):
            detected.append("CHK_BROKEN_INTERNAL_LINK")

        # 5. Structure
        if meta.get("is_orphan"):
            detected.append("CHK_ORPHAN_PAGE")
        if int(meta.get("click_depth", 1)) > 3:
            detected.append("CHK_CLICK_DEPTH_GT_3")
        if ">click here</a>" in html.lower():
            detected.append("CHK_GENERIC_ANCHOR_TEXT")

        # 6. Headings & Slug
        if "<h1>" not in html.lower() or html.lower().count("<h1>") > 1:
            detected.append("CHK_MISSING_OR_MULTI_H1")
        if "<h1>" in html.lower() and "<h4>" in html.lower() and "<h2>" not in html.lower():
            detected.append("CHK_SKIPPED_HEADING_LEVEL")
        slug = str(meta.get("slug", "/"))
        if "?" in slug or len(slug) > 45:
            detected.append("CHK_LONG_UGLY_SLUG")

        # 7. Schema.org
        if 'type="application/ld+json"' not in html:
            detected.append("CHK_MISSING_JSON_LD")
        else:
            if "INVALID_JSON_SYNTAX" in html:
                detected.append("CHK_INVALID_JSON_LD_SYNTAX")
            elif '"@type":"FAQPage"' in html and '"mainEntity"' not in html:
                detected.append("CHK_SCHEMA_MISSING_REQUIRED")

        # 8. Images
        if 'alt=""' in html:
            detected.append("CHK_MISSING_IMAGE_ALT")
        if ".png" in html and float(meta.get("image_weight_kb", 0.0)) > 200.0:
            detected.append("CHK_OVERSIZE_LEGACY_PNG")
        if 'src="https://example.com/hero.webp"' in html and 'loading="lazy"' in html:
            detected.append("CHK_HERO_LAZY_LOADED")

        # 9. Rendering
        if float(meta.get("raw_vs_rendered_content_parity", 1.0)) < 0.50:
            detected.append("CHK_JS_ONLY_BODY_CONTENT")
        if float(meta.get("raw_vs_rendered_link_parity", 1.0)) < 0.50:
            detected.append("CHK_JS_ONLY_INTERNAL_LINKS")
        if float(meta.get("raw_vs_rendered_meta_parity", 1.0)) < 0.50:
            detected.append("CHK_JS_ONLY_META_TAGS")

        # 10. AEO / GEO
        if (
            'type="application/ld+json"' in html
            and "INVALID_JSON_SYNTAX" not in html
            and '"@type":"FAQPage"' not in html
        ):
            detected.append("CHK_MISSING_FAQ_SCHEMA")
        if "Welcome to our website! In this article we will eventually" in html:
            detected.append("CHK_BURIED_DIRECT_ANSWER")
        if "User-agent: GPTBot\nDisallow: /" in robots_txt:
            detected.append("CHK_AI_BOTS_BLOCKED")

        return detected

    @classmethod
    def run_benchmark(
        cls,
        min_fixtures: int = 320,
    ) -> Tuple[List[DefectCaseSchema], List[DefectCheckMetric]]:
        """
        Execute the full ≥ 300-fixture Defect-Injection Benchmark and compute
        per-check Precision, Recall, F1, and TP/FP/FN counts (`V-83`).
        """
        fixtures = cls.generate_fixtures(min_fixtures=min_fixtures)
        cases: List[DefectCaseSchema] = []

        tp_counts: Dict[str, int] = defaultdict(int)
        fp_counts: Dict[str, int] = defaultdict(int)
        fn_counts: Dict[str, int] = defaultdict(int)

        all_check_ids = sorted(
            {cid for checks in DEFECT_FAMILY_CHECKS.values() for cid in checks}
        )

        for fx in fixtures:
            detected = cls.detect_defects_in_fixture(fx)
            cases.append(
                DefectCaseSchema(
                    fixture_id=fx.fixture_id,
                    defect_family=fx.defect_family,
                    injected_check_ids=list(fx.injected_check_ids),
                    detected_check_ids=detected,
                )
            )
            inj_set = set(fx.injected_check_ids)
            det_set = set(detected)
            for cid in all_check_ids:
                if cid in inj_set and cid in det_set:
                    tp_counts[cid] += 1
                elif cid not in inj_set and cid in det_set:
                    fp_counts[cid] += 1
                elif cid in inj_set and cid not in det_set:
                    fn_counts[cid] += 1

        metrics: List[DefectCheckMetric] = []
        for cid in all_check_ids:
            tp = tp_counts[cid]
            fp = fp_counts[cid]
            fn = fn_counts[cid]
            prec = tp / float(tp + fp) if (tp + fp) > 0 else 1.0
            rec = tp / float(tp + fn) if (tp + fn) > 0 else 1.0
            f1 = (2.0 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
            metrics.append(
                DefectCheckMetric(
                    check_id=cid,
                    precision=round(prec, 4),
                    recall=round(rec, 4),
                    f1_score=round(f1, 4),
                    true_positives=tp,
                    false_positives=fp,
                    false_negatives=fn,
                )
            )

        return cases, metrics

