"""
Type-wise Schema.org JSON-LD Validator & @id Entity Graph Inspector (Module 1 B-01 & V-29).
Validates required and recommended properties across major Schema.org types, inspects @id entity
linking, and verifies FAQPage / HowTo / QAPage AEO structured data completeness.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Set, Tuple

SCHEMA_RULES: Dict[str, Tuple[Tuple[str, ...], Tuple[str, ...]]] = {
    "Article": (
        ("headline", "author"),
        ("datePublished", "dateModified", "image", "publisher", "description"),
    ),
    "NewsArticle": (
        ("headline", "author", "datePublished"),
        ("dateModified", "image", "publisher", "description"),
    ),
    "BlogPosting": (
        ("headline", "author"),
        ("datePublished", "dateModified", "image", "publisher", "description"),
    ),
    "TechArticle": (
        ("headline", "author"),
        ("datePublished", "dateModified", "proficiencyLevel", "description"),
    ),
    "FAQPage": (
        ("mainEntity",),
        ("name", "description"),
    ),
    "HowTo": (
        ("name", "step"),
        ("description", "totalTime", "tool", "supply"),
    ),
    "QAPage": (
        ("mainEntity",),
        ("name", "breadcrumb"),
    ),
    "Organization": (
        ("name", "url"),
        ("logo", "sameAs", "contactPoint", "description"),
    ),
    "LocalBusiness": (
        ("name", "address", "telephone"),
        ("url", "geo", "openingHoursSpecification", "priceRange"),
    ),
    "Product": (
        ("name",),
        ("description", "offers", "brand", "aggregateRating", "sku"),
    ),
    "SoftwareApplication": (
        ("name",),
        ("applicationCategory", "operatingSystem", "offers", "aggregateRating"),
    ),
    "Person": (
        ("name",),
        ("jobTitle", "url", "sameAs", "worksFor"),
    ),
    "BreadcrumbList": (
        ("itemListElement",),
        ("name",),
    ),
    "WebPage": (
        ("name",),
        ("url", "description", "inLanguage", "isPartOf"),
    ),
    "WebSite": (
        ("name", "url"),
        ("potentialAction", "publisher"),
    ),
}

AEO_ANSWER_SCHEMA_TYPES: Set[str] = {"FAQPage", "HowTo", "QAPage"}


@dataclass
class SchemaEntityValidation:
    """Validation result for a single flattened Schema.org JSON-LD entity."""

    schema_type: str
    entity_id: str = ""
    missing_required: List[str] = field(default_factory=list)
    missing_recommended: List[str] = field(default_factory=list)
    referenced_ids: List[str] = field(default_factory=list)
    is_valid: bool = True
    notes: List[str] = field(default_factory=list)


@dataclass
class SchemaValidationSummary:
    """Aggregated Schema.org audit report for a page (feeds Module 1, Module 12, Module 16)."""

    detected_types: List[str] = field(default_factory=list)
    entities: List[SchemaEntityValidation] = field(default_factory=list)
    faq_schema_present: bool = False
    howto_schema_present: bool = False
    qapage_schema_present: bool = False
    aeo_schema_valid: bool = False
    declared_ids: List[str] = field(default_factory=list)
    referenced_ids: List[str] = field(default_factory=list)
    dangling_id_refs: List[str] = field(default_factory=list)
    has_id_graph_linking: bool = False
    completeness_score: float = 0.0
    headlines_and_names: List[str] = field(default_factory=list)
    issues: List[str] = field(default_factory=list)


class SchemaOrgValidator:
    """
    Flattens and validates JSON-LD Schema.org blocks, checking type-specific required
    and recommended properties, FAQPage/HowTo/QAPage structure, and @id entity graph links.
    """

    @staticmethod
    def _normalize_type(raw_type: Any) -> List[str]:
        if isinstance(raw_type, str) and raw_type.strip():
            t = raw_type.strip().rsplit("/", 1)[-1]
            return [t]
        if isinstance(raw_type, list):
            result: List[str] = []
            for item in raw_type:
                if isinstance(item, str) and item.strip():
                    result.append(item.strip().rsplit("/", 1)[-1])
            return result
        return []

    def _flatten_entities(self, blocks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Recursively extract typed Schema.org entity dictionaries from top-level and @graph."""
        flattened: List[Dict[str, Any]] = []

        def _visit(node: Any) -> None:
            if isinstance(node, list):
                for item in node:
                    _visit(item)
                return
            if not isinstance(node, dict):
                return

            if "@graph" in node and isinstance(node["@graph"], list):
                for g_item in node["@graph"]:
                    _visit(g_item)

            types = self._normalize_type(node.get("@type"))
            if types:
                flattened.append(node)

            for k, v in node.items():
                if k in {"@graph", "@context", "@type", "@id"}:
                    continue
                if isinstance(v, (dict, list)):
                    _visit(v)

        for block in blocks:
            _visit(block)
        return flattened

    @staticmethod
    def _extract_referenced_ids(entity: Dict[str, Any]) -> List[str]:
        """Find nested {'@id': '...'} references inside an entity's properties."""
        refs: List[str] = []

        def _scan(val: Any) -> None:
            if isinstance(val, dict):
                ref_id = val.get("@id")
                if isinstance(ref_id, str) and ref_id.strip():
                    refs.append(ref_id.strip())
                for k, sub in val.items():
                    if k != "@id":
                        _scan(sub)
            elif isinstance(val, list):
                for item in val:
                    _scan(item)

        for key, value in entity.items():
            if key not in {"@id", "@context", "@type", "@graph"}:
                _scan(value)
        return refs

    @staticmethod
    def _validate_faq_entity(entity: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """Verify FAQPage has mainEntity containing Question objects with name & acceptedAnswer.text."""
        issues: List[str] = []
        main_ent = entity.get("mainEntity")
        if not main_ent:
            return False, ["FAQPage is missing 'mainEntity' array of Question items."]

        items = main_ent if isinstance(main_ent, list) else [main_ent]
        valid_q_count = 0
        for idx, q_obj in enumerate(items):
            if not isinstance(q_obj, dict):
                continue
            q_name = str(q_obj.get("name") or "").strip()
            ans = q_obj.get("acceptedAnswer")
            ans_text = ""
            if isinstance(ans, dict):
                ans_text = str(ans.get("text") or "").strip()
            elif isinstance(ans, str):
                ans_text = ans.strip()

            if q_name and ans_text:
                valid_q_count += 1
            else:
                issues.append(
                    f"FAQPage Question #{idx + 1} is missing 'name' or 'acceptedAnswer.text'."
                )

        if valid_q_count == 0:
            issues.append("FAQPage contains zero valid Question+AcceptedAnswer pairs.")
            return False, issues
        return len(issues) == 0, issues

    def validate(self, schema_blocks: List[Dict[str, Any]]) -> SchemaValidationSummary:
        """Validate all JSON-LD blocks extracted from a webpage."""
        summary = SchemaValidationSummary()
        if not schema_blocks:
            summary.issues.append("No JSON-LD Schema.org structured data detected on page.")
            return summary

        entities = self._flatten_entities(schema_blocks)
        if not entities:
            summary.issues.append("JSON-LD script present, but no typed (@type) entities found.")
            return summary

        entity_scores: List[float] = []
        declared_set: Set[str] = set()
        referenced_set: Set[str] = set()

        for ent in entities:
            types = self._normalize_type(ent.get("@type"))
            ent_id = str(ent.get("@id") or "").strip()
            if ent_id and ent_id not in declared_set:
                declared_set.add(ent_id)
                summary.declared_ids.append(ent_id)

            for h_key in ("headline", "name", "alternativeHeadline"):
                h_val = ent.get(h_key)
                if isinstance(h_val, str) and h_val.strip():
                    if h_val.strip() not in summary.headlines_and_names:
                        summary.headlines_and_names.append(h_val.strip())

            refs = self._extract_referenced_ids(ent)
            for r in refs:
                if r not in referenced_set:
                    referenced_set.add(r)
                    summary.referenced_ids.append(r)

            for s_type in types:
                if s_type not in summary.detected_types:
                    summary.detected_types.append(s_type)

                if s_type == "FAQPage":
                    summary.faq_schema_present = True
                elif s_type == "HowTo":
                    summary.howto_schema_present = True
                elif s_type == "QAPage":
                    summary.qapage_schema_present = True

                req_props, rec_props = SCHEMA_RULES.get(s_type, ((), ()))
                missing_req = [
                    p for p in req_props if p not in ent or ent.get(p) in (None, "", [], {})
                ]
                missing_rec = [
                    p for p in rec_props if p not in ent or ent.get(p) in (None, "", [], {})
                ]
                notes: List[str] = []
                is_valid = len(missing_req) == 0

                if s_type == "FAQPage":
                    faq_ok, faq_issues = self._validate_faq_entity(ent)
                    if not faq_ok:
                        is_valid = False
                        notes.extend(faq_issues)
                    else:
                        summary.aeo_schema_valid = True
                elif s_type in {"HowTo", "QAPage"} and is_valid:
                    summary.aeo_schema_valid = True

                if missing_req:
                    msg = f"{s_type} is missing required properties: {', '.join(missing_req)}."
                    notes.append(msg)
                    summary.issues.append(msg)
                if missing_rec:
                    notes.append(
                        f"{s_type} is missing recommended properties: {', '.join(missing_rec)}."
                    )
                for n in notes:
                    if n not in summary.issues and "missing required" not in n and "FAQPage" in n:
                        summary.issues.append(n)

                # Compute per-entity completeness score in [0.0, 1.0]
                req_score = (
                    (len(req_props) - len(missing_req)) / float(len(req_props))
                    if req_props
                    else 1.0
                )
                rec_score = (
                    (len(rec_props) - len(missing_rec)) / float(len(rec_props))
                    if rec_props
                    else 1.0
                )
                ent_score = 0.70 * req_score + 0.30 * rec_score
                if not is_valid:
                    ent_score = min(ent_score, 0.50)
                entity_scores.append(ent_score)

                summary.entities.append(
                    SchemaEntityValidation(
                        schema_type=s_type,
                        entity_id=ent_id,
                        missing_required=missing_req,
                        missing_recommended=missing_rec,
                        referenced_ids=refs,
                        is_valid=is_valid,
                        notes=notes,
                    )
                )

        # Inspect @id entity graph links
        for r_id in summary.referenced_ids:
            if r_id.startswith("#") or "#" in r_id:
                if r_id not in declared_set and not any(
                    d.endswith(r_id) for d in declared_set
                ):
                    summary.dangling_id_refs.append(r_id)

        summary.has_id_graph_linking = bool(
            len(summary.declared_ids) >= 1 and len(summary.referenced_ids) >= 1
        )
        base_completeness = (
            sum(entity_scores) / float(len(entity_scores)) if entity_scores else 0.0
        )
        id_bonus = 0.10 if summary.declared_ids else 0.0
        summary.completeness_score = round(min(1.0, base_completeness + id_bonus), 4)
        return summary

