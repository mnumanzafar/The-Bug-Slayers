"""
M17.3 Fix Pack Generator & Validators (V-52, v2_modules_spec.md §17.3).

Generates a downloadable bundle of validated artifacts:
improved title/meta, JSON-LD, FAQPage, llms.txt, robots.txt AI-bot rules,
clean sitemap, redirect map, image alt-text suggestions, expert-interview
questions, and content brief. Every artifact passes a validator before offering.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Sequence
from uuid import UUID, uuid4

from contracts.common import EvidenceLabel
from contracts.v2_schemas import FixPackArtifact, FixPackSchema


# ─── Validators ─────────────────────────────────────────────────────────────

def _validate_json_ld(content: str) -> tuple[bool, List[str]]:
    """Validate JSON-LD: must be valid JSON with @context and @type."""
    notes: List[str] = []
    try:
        data = json.loads(content)
    except (json.JSONDecodeError, ValueError) as exc:
        return False, [f"Invalid JSON: {exc}"]

    if isinstance(data, list):
        # @graph array
        if not data:
            return False, ["Empty JSON-LD array"]
        data = data[0] if len(data) == 1 else {"@graph": data}

    if isinstance(data, dict):
        if "@context" not in data and "@graph" not in data:
            notes.append("Missing @context field")
        if "@type" not in data and "@graph" not in data:
            notes.append("Missing @type field")
        if "@id" not in data and "@graph" not in data:
            notes.append("Recommended: add @id for entity graph linkage")

        # Validate known schema.org types
        schema_type = data.get("@type", "")
        valid_types = {
            "Organization", "LocalBusiness", "Article", "Product",
            "FAQPage", "BreadcrumbList", "WebPage", "WebSite",
            "HowTo", "QAPage", "Person", "Event",
        }
        if schema_type and schema_type not in valid_types:
            notes.append(f"Uncommon @type: {schema_type}")

        if notes and all("Recommended" in n or "Uncommon" in n for n in notes):
            return True, notes
        if any("Missing" in n for n in notes):
            return False, notes
    else:
        return False, ["JSON-LD root must be an object or array"]

    return True, notes


def _validate_xml_wellformed(content: str) -> tuple[bool, List[str]]:
    """Validate XML well-formedness."""
    notes: List[str] = []
    try:
        import xml.etree.ElementTree as ET
        ET.fromstring(content)
    except Exception as exc:
        return False, [f"XML parse error: {exc}"]
    return True, notes


def _validate_robots_txt(content: str) -> tuple[bool, List[str]]:
    """Validate robots.txt format: must contain User-agent directives."""
    notes: List[str] = []
    lines = content.strip().split("\n")
    has_user_agent = False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("#") or not stripped:
            continue
        if stripped.lower().startswith("user-agent:"):
            has_user_agent = True
        elif not any(stripped.lower().startswith(d) for d in (
            "disallow:", "allow:", "sitemap:", "crawl-delay:",
        )):
            notes.append(f"Unknown directive: {stripped}")

    if not has_user_agent:
        return False, ["Missing User-agent directive"]
    return True, notes


def _validate_llms_txt(content: str) -> tuple[bool, List[str]]:
    """Validate llms.txt: should have structured sections with URLs."""
    notes: List[str] = []
    if len(content.strip()) < 20:
        return False, ["Content too short for llms.txt"]

    lines = content.strip().split("\n")
    has_heading = any(line.strip().startswith("#") for line in lines)
    has_url = bool(re.search(r'https?://', content))

    if not has_heading:
        notes.append("Recommended: add markdown headings for sections")
    if not has_url:
        notes.append("Recommended: include documentation URLs")

    return True, notes


def _validate_redirect_map(content: str) -> tuple[bool, List[str]]:
    """Validate redirect map: each line should be source → destination."""
    notes: List[str] = []
    lines = [l.strip() for l in content.strip().split("\n") if l.strip() and not l.strip().startswith("#")]

    if not lines:
        return False, ["Empty redirect map"]

    for i, line in enumerate(lines, 1):
        # Support .htaccess RewriteRule, nginx rewrite, or simple from→to
        if not re.search(r'(?:RewriteRule|rewrite|redirect|\s+/\S+\s+/\S+)', line, re.I):
            if not re.search(r'/\S+\s+(?:https?://|/)\S+', line):
                notes.append(f"Line {i}: unclear redirect format")

    return True, notes


def _validate_length(content: str, min_len: int = 10, max_len: int = 50000) -> tuple[bool, List[str]]:
    """Generic length validator."""
    if len(content) < min_len:
        return False, [f"Content too short ({len(content)} chars, minimum {min_len})"]
    if len(content) > max_len:
        return False, [f"Content too long ({len(content)} chars, maximum {max_len})"]
    return True, []


# ─── Validator dispatch ─────────────────────────────────────────────────────

_VALIDATORS = {
    "json_ld": _validate_json_ld,
    "faq_block": _validate_json_ld,  # FAQ block is also JSON-LD
    "sitemap_xml": _validate_xml_wellformed,
    "robots_txt": _validate_robots_txt,
    "llms_txt": _validate_llms_txt,
    "redirect_map": _validate_redirect_map,
}


# ─── Artifact generators ───────────────────────────────────────────────────

def _generate_meta_tags(
    title: str,
    description: str,
    url: str,
) -> str:
    """Generate improved title and meta description HTML tags."""
    # Truncate title to 60 chars, description to 155 chars
    safe_title = title[:60].strip()
    safe_desc = description[:155].strip()
    return (
        f'<title>{safe_title}</title>\n'
        f'<meta name="description" content="{safe_desc}">\n'
        f'<link rel="canonical" href="{url}">'
    )


def _generate_json_ld(
    schema_type: str,
    name: str,
    url: str,
    description: str = "",
    extra_props: Optional[Dict[str, Any]] = None,
) -> str:
    """Generate JSON-LD with @id entity graph linkage."""
    data: Dict[str, Any] = {
        "@context": "https://schema.org",
        "@type": schema_type,
        "@id": f"{url}#/{schema_type.lower()}",
        "name": name,
        "url": url,
    }
    if description:
        data["description"] = description
    if extra_props:
        data.update(extra_props)
    return json.dumps(data, indent=2, ensure_ascii=False)


def _generate_faq_block(questions_answers: Sequence[tuple[str, str]]) -> str:
    """Generate FAQPage JSON-LD from Q&A pairs."""
    entities = []
    for q, a in questions_answers:
        entities.append({
            "@type": "Question",
            "name": q,
            "acceptedAnswer": {
                "@type": "Answer",
                "text": a,
            },
        })
    data = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": entities,
    }
    return json.dumps(data, indent=2, ensure_ascii=False)


def _generate_llms_txt(
    site_name: str,
    site_url: str,
    description: str,
    sections: Optional[Dict[str, str]] = None,
) -> str:
    """Generate llms.txt for AI bot guidance."""
    lines = [
        f"# {site_name}",
        "",
        f"> {description}",
        "",
        f"## About",
        f"- Website: {site_url}",
        "",
    ]
    if sections:
        for heading, content in sections.items():
            lines.append(f"## {heading}")
            lines.append(content)
            lines.append("")
    return "\n".join(lines)


def _generate_robots_txt(
    site_url: str,
    ai_bot_rules: Optional[Dict[str, str]] = None,
) -> str:
    """Generate robots.txt with AI bot rules."""
    lines = [
        "User-agent: *",
        "Allow: /",
        "",
        f"Sitemap: {site_url.rstrip('/')}/sitemap.xml",
        "",
    ]
    # Default AI bot rules
    bots = ai_bot_rules or {
        "GPTBot": "Allow: /",
        "Google-Extended": "Allow: /",
        "PerplexityBot": "Allow: /",
        "ClaudeBot": "Allow: /",
        "Bytespider": "Disallow: /",
    }
    for bot_name, rule in bots.items():
        lines.append(f"User-agent: {bot_name}")
        lines.append(rule)
        lines.append("")
    return "\n".join(lines)


def _generate_sitemap_xml(urls: Sequence[str]) -> str:
    """Generate a basic XML sitemap."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    xml_lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    for url in urls:
        xml_lines.append(f"  <url>")
        xml_lines.append(f"    <loc>{url}</loc>")
        xml_lines.append(f"    <lastmod>{now}</lastmod>")
        xml_lines.append(f"    <changefreq>weekly</changefreq>")
        xml_lines.append(f"    <priority>0.8</priority>")
        xml_lines.append(f"  </url>")
    xml_lines.append("</urlset>")
    return "\n".join(xml_lines)


def _generate_redirect_map(redirects: Sequence[tuple[str, str]]) -> str:
    """Generate .htaccess redirect map."""
    lines = [
        "# Redirect Map — Generated by The Bug Slayers",
        "# Format: RewriteRule source destination [R=301,L]",
        "",
        "RewriteEngine On",
        "",
    ]
    for source, dest in redirects:
        escaped_source = re.escape(source.lstrip("/"))
        lines.append(f"RewriteRule ^{escaped_source}$ {dest} [R=301,L]")
    return "\n".join(lines)


def _generate_alt_text_suggestions(
    images: Sequence[Dict[str, str]],
) -> str:
    """Generate image alt-text improvement suggestions."""
    lines = ["# Image Alt-Text Suggestions", ""]
    for img in images:
        src = img.get("src", "unknown")
        current_alt = img.get("alt", "")
        suggested = img.get("suggested_alt", f"Descriptive alt text for {src}")
        lines.append(f"## `{src}`")
        lines.append(f"- **Current alt:** {current_alt or '(empty)'}")
        lines.append(f"- **Suggested alt:** {suggested}")
        lines.append("")
    return "\n".join(lines)


def _generate_expert_questions(
    gaps: Sequence[str],
    topic: str,
) -> str:
    """Generate expert-interview questions for E-E-A-T / first-hand evidence gaps."""
    lines = [
        f"# Expert Interview Questions — {topic}",
        "",
        "These questions address first-hand experience and evidence gaps",
        "identified during the content audit. Answers will strengthen E-E-A-T signals.",
        "",
    ]
    for i, gap in enumerate(gaps, 1):
        lines.append(f"## Gap {i}: {gap}")
        lines.append(f"1. What specific results have you personally observed regarding {gap.lower()}?")
        lines.append(f"2. Can you share a concrete example or case study from your direct experience?")
        lines.append(f"3. What data or measurements support your position on {gap.lower()}?")
        lines.append(f"4. What common misconceptions exist about {gap.lower()}, and what does the evidence actually show?")
        lines.append("")
    return "\n".join(lines)


def _generate_content_brief(
    topic: str,
    headings: Sequence[str],
    questions: Sequence[str],
    evidence_notes: Sequence[str],
) -> str:
    """Generate a content brief with recommended structure."""
    lines = [
        f"# Content Brief — {topic}",
        "",
        "## Recommended Heading Structure",
        "",
    ]
    for h in headings:
        lines.append(f"- {h}")
    lines.append("")
    lines.append("## Key Questions to Answer")
    lines.append("")
    for q in questions:
        lines.append(f"- {q}")
    lines.append("")
    lines.append("## Evidence & Sources to Include")
    lines.append("")
    for ev in evidence_notes:
        lines.append(f"- {ev}")
    lines.append("")
    return "\n".join(lines)


# ─── Main generator ────────────────────────────────────────────────────────

class FixPackGenerator:
    """
    Generates a complete Fix Pack bundle with validated artifacts.
    Each artifact passes its type-specific validator before being included.
    """

    def generate_fixpack(
        self,
        job_id: UUID,
        page_url: str,
        page_title: str = "",
        page_description: str = "",
        schema_type: str = "WebPage",
        faq_pairs: Optional[Sequence[tuple[str, str]]] = None,
        site_urls: Optional[Sequence[str]] = None,
        redirects: Optional[Sequence[tuple[str, str]]] = None,
        images: Optional[Sequence[Dict[str, str]]] = None,
        eeat_gaps: Optional[Sequence[str]] = None,
        topic: str = "",
        brief_headings: Optional[Sequence[str]] = None,
        brief_questions: Optional[Sequence[str]] = None,
        brief_evidence: Optional[Sequence[str]] = None,
    ) -> FixPackSchema:
        """Generate and validate all applicable Fix Pack artifacts."""
        artifacts: List[FixPackArtifact] = []

        # 1. Meta tags
        if page_title or page_description:
            meta_content = _generate_meta_tags(
                page_title or "Untitled", page_description or "", page_url,
            )
            passed, notes = _validate_length(meta_content)
            artifacts.append(FixPackArtifact(
                artifact_type="meta_tags",
                filename="meta_tags.html",
                content=meta_content,
                validator_passed=passed,
                validation_notes=notes,
            ))

        # 2. JSON-LD
        json_ld_content = _generate_json_ld(
            schema_type, page_title or "Page", page_url, page_description,
        )
        jld_passed, jld_notes = _validate_json_ld(json_ld_content)
        artifacts.append(FixPackArtifact(
            artifact_type="json_ld",
            filename="schema.json",
            content=json_ld_content,
            validator_passed=jld_passed,
            validation_notes=jld_notes,
        ))

        # 3. FAQ block (if Q&A pairs provided)
        if faq_pairs:
            faq_content = _generate_faq_block(faq_pairs)
            faq_passed, faq_notes = _validate_json_ld(faq_content)
            artifacts.append(FixPackArtifact(
                artifact_type="faq_block",
                filename="faq_schema.json",
                content=faq_content,
                validator_passed=faq_passed,
                validation_notes=faq_notes,
            ))

        # 4. llms.txt
        llms_content = _generate_llms_txt(
            page_title or "Site", page_url, page_description or "Website",
        )
        llms_passed, llms_notes = _validate_llms_txt(llms_content)
        artifacts.append(FixPackArtifact(
            artifact_type="llms_txt",
            filename="llms.txt",
            content=llms_content,
            validator_passed=llms_passed,
            validation_notes=llms_notes,
        ))

        # 5. robots.txt
        robots_content = _generate_robots_txt(page_url)
        robots_passed, robots_notes = _validate_robots_txt(robots_content)
        artifacts.append(FixPackArtifact(
            artifact_type="robots_txt",
            filename="robots.txt",
            content=robots_content,
            validator_passed=robots_passed,
            validation_notes=robots_notes,
        ))

        # 6. Sitemap XML
        urls = list(site_urls) if site_urls else [page_url]
        sitemap_content = _generate_sitemap_xml(urls)
        sm_passed, sm_notes = _validate_xml_wellformed(sitemap_content)
        artifacts.append(FixPackArtifact(
            artifact_type="sitemap_xml",
            filename="sitemap.xml",
            content=sitemap_content,
            validator_passed=sm_passed,
            validation_notes=sm_notes,
        ))

        # 7. Redirect map (if redirects provided)
        if redirects:
            redir_content = _generate_redirect_map(redirects)
            redir_passed, redir_notes = _validate_redirect_map(redir_content)
            artifacts.append(FixPackArtifact(
                artifact_type="redirect_map",
                filename=".htaccess",
                content=redir_content,
                validator_passed=redir_passed,
                validation_notes=redir_notes,
            ))

        # 8. Image alt-text suggestions
        if images:
            alt_content = _generate_alt_text_suggestions(images)
            alt_passed, alt_notes = _validate_length(alt_content)
            artifacts.append(FixPackArtifact(
                artifact_type="image_alt_suggestions",
                filename="alt_text_suggestions.md",
                content=alt_content,
                validator_passed=alt_passed,
                validation_notes=alt_notes,
            ))

        # 9. Expert interview questions (for E-E-A-T gaps)
        if eeat_gaps:
            eq_content = _generate_expert_questions(eeat_gaps, topic or "Topic")
            eq_passed, eq_notes = _validate_length(eq_content, min_len=20)
            artifacts.append(FixPackArtifact(
                artifact_type="expert_interview_questions",
                filename="expert_questions.md",
                content=eq_content,
                validator_passed=eq_passed,
                validation_notes=eq_notes,
            ))

        # 10. Content brief
        if brief_headings or brief_questions:
            brief_content = _generate_content_brief(
                topic or "Topic",
                brief_headings or [],
                brief_questions or [],
                brief_evidence or [],
            )
            brief_passed, brief_notes = _validate_length(brief_content, min_len=20)
            artifacts.append(FixPackArtifact(
                artifact_type="content_brief",
                filename="content_brief.md",
                content=brief_content,
                validator_passed=brief_passed,
                validation_notes=brief_notes,
            ))

        all_validated = all(a.validator_passed for a in artifacts)

        return FixPackSchema(
            job_id=job_id,
            artifacts=artifacts,
            all_validated=all_validated,
            evidence_label=EvidenceLabel.RULE,
        )

