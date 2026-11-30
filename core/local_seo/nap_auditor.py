"""
M19 Local SEO & NAP Consistency Auditor (V-44, methodology.md §13).

Extracts NAP (Name, Address, Phone) from HTML/schema, normalizes phone to E.164,
scores consistency across pages/directories, validates LocalBusiness schema
completeness, checks city keywords in title/H1.
"""
from __future__ import annotations

import re
from typing import Dict, List, Optional, Sequence, Tuple
from uuid import UUID

from contracts.common import EvidenceLabel
from contracts.v2_schemas import LocalSEOResult, NAPMismatchRow, NAPRecordSchema

# ── Phone normalization ─────────────────────────────────────────────────────

# Try phonenumbers library; fallback to regex-based normalization
try:
    import phonenumbers  # type: ignore[import-untyped]

    HAS_PHONENUMBERS = True
except ImportError:
    HAS_PHONENUMBERS = False


def normalize_phone_e164(raw_phone: str, default_region: str = "US") -> Optional[str]:
    """
    Normalize a raw phone string to E.164 format.
    Uses phonenumbers library when available; regex fallback otherwise.
    """
    if not raw_phone or not raw_phone.strip():
        return None

    cleaned = raw_phone.strip()

    if HAS_PHONENUMBERS:
        try:
            parsed = phonenumbers.parse(cleaned, default_region)
            if phonenumbers.is_valid_number(parsed):
                return phonenumbers.format_number(
                    parsed, phonenumbers.PhoneNumberFormat.E164,
                )
        except Exception:
            pass

    # Regex fallback: strip non-digit chars, prepend + if missing
    digits = re.sub(r"[^\d+]", "", cleaned)
    if not digits:
        return None
    if digits.startswith("+"):
        return digits if len(digits) >= 8 else None
    if len(digits) == 10:
        return f"+1{digits}"  # Assume US
    if len(digits) == 11 and digits.startswith("1"):
        return f"+{digits}"
    if len(digits) >= 8:
        return f"+{digits}"
    return None


# ── Address normalization ───────────────────────────────────────────────────

def _normalize_address(raw: str) -> str:
    """Normalize address for comparison: lowercase, collapse whitespace, strip punctuation."""
    text = raw.lower().strip()
    text = re.sub(r"[,.\-#]", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


# ── Fuzzy matching ──────────────────────────────────────────────────────────

def _token_set_ratio(a: str, b: str) -> float:
    """
    Simple token-set similarity ratio (0-100).
    methodology.md §13: fuzzy matching with token-set ratio ≥ 90.
    """
    if not a and not b:
        return 100.0
    if not a or not b:
        return 0.0

    tokens_a = set(a.lower().split())
    tokens_b = set(b.lower().split())

    if not tokens_a and not tokens_b:
        return 100.0
    if not tokens_a or not tokens_b:
        return 0.0

    intersection = tokens_a & tokens_b
    union = tokens_a | tokens_b
    return round((len(intersection) / len(union)) * 100.0, 1)


# ── NAP extraction ──────────────────────────────────────────────────────────

# Phone regex patterns
_PHONE_PATTERNS = [
    re.compile(r"\+?\d[\d\s\-().]{7,}\d"),
    re.compile(r"\(\d{3}\)\s*\d{3}[\s\-]?\d{4}"),
    re.compile(r"\d{3}[\s\-]\d{3}[\s\-]\d{4}"),
]

# Address-like patterns
_ADDRESS_PATTERN = re.compile(
    r"\d+\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\s*(?:St\.?|Ave\.?|Rd\.?|Blvd\.?|Dr\.?|"
    r"Lane|Court|Ct\.?|Place|Pl\.?|Way|Circle|Cir\.?|Highway|Hwy\.?|Suite\s+\d+|"
    r"#\s*\d+)[,\s]*(?:[A-Z]{2}\s+\d{5})?",
    re.IGNORECASE,
)


def extract_nap_from_text(
    text: str,
    source_label: str = "page",
) -> NAPRecordSchema:
    """Extract NAP record from visible text using regex patterns."""
    raw_phone = ""
    for pat in _PHONE_PATTERNS:
        match = pat.search(text)
        if match:
            raw_phone = match.group().strip()
            break

    raw_address = ""
    addr_match = _ADDRESS_PATTERN.search(text)
    if addr_match:
        raw_address = addr_match.group().strip()

    # Name extraction: first line or bold text as business name heuristic
    raw_name = ""
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    if lines:
        # Use first non-empty short line as potential business name
        for line in lines[:5]:
            if 3 <= len(line) <= 80 and not re.match(r"^\d", line):
                raw_name = line
                break

    return NAPRecordSchema(
        source_label=source_label,
        raw_name=raw_name,
        raw_address=raw_address,
        raw_phone=raw_phone,
        normalized_phone_e164=normalize_phone_e164(raw_phone) if raw_phone else None,
        normalized_address=_normalize_address(raw_address),
    )


def extract_nap_from_schema(
    schema_data: Dict,
    source_label: str = "schema",
) -> Optional[NAPRecordSchema]:
    """Extract NAP from a LocalBusiness JSON-LD schema object."""
    schema_type = schema_data.get("@type", "")
    if schema_type not in ("LocalBusiness", "Organization", "Restaurant",
                           "Store", "MedicalBusiness", "LegalService"):
        return None

    raw_name = schema_data.get("name", "")
    raw_phone = schema_data.get("telephone", "")

    address = schema_data.get("address", {})
    if isinstance(address, dict):
        parts = [
            address.get("streetAddress", ""),
            address.get("addressLocality", ""),
            address.get("addressRegion", ""),
            address.get("postalCode", ""),
        ]
        raw_address = ", ".join(p for p in parts if p)
    elif isinstance(address, str):
        raw_address = address
    else:
        raw_address = ""

    return NAPRecordSchema(
        source_label=source_label,
        raw_name=raw_name,
        raw_address=raw_address,
        raw_phone=raw_phone,
        normalized_phone_e164=normalize_phone_e164(raw_phone) if raw_phone else None,
        normalized_address=_normalize_address(raw_address),
    )


# ── LocalBusiness schema validation ─────────────────────────────────────────

_LOCAL_BUSINESS_REQUIRED = {"name", "address", "telephone"}
_LOCAL_BUSINESS_RECOMMENDED = {
    "url", "geo", "openingHoursSpecification", "priceRange",
    "sameAs", "areaServed", "image",
}


def validate_local_business_schema(schema_data: Dict) -> Tuple[bool, List[str]]:
    """
    Validate LocalBusiness schema completeness.
    Returns (is_valid, list_of_missing_fields).
    """
    if not schema_data or schema_data.get("@type") not in (
        "LocalBusiness", "Restaurant", "Store", "MedicalBusiness", "LegalService",
    ):
        return False, ["Not a LocalBusiness schema type"]

    missing: List[str] = []
    for field in _LOCAL_BUSINESS_REQUIRED:
        if not schema_data.get(field):
            missing.append(f"Required: {field}")

    for field in _LOCAL_BUSINESS_RECOMMENDED:
        if not schema_data.get(field):
            missing.append(f"Recommended: {field}")

    is_valid = not any("Required" in m for m in missing)
    return is_valid, missing


# ── Main auditor ────────────────────────────────────────────────────────────

class NAPAuditor:
    """
    Audits NAP consistency across pages and directories.
    Scores consistency, detects mismatches, validates LocalBusiness schema.
    """

    def __init__(self, fuzzy_threshold: float = 90.0) -> None:
        self.fuzzy_threshold = float(fuzzy_threshold)

    def _select_canonical(
        self,
        records: Sequence[NAPRecordSchema],
    ) -> Optional[NAPRecordSchema]:
        """Select canonical NAP: prefer schema source, then most complete record."""
        if not records:
            return None

        # Prefer schema-sourced records
        schema_records = [r for r in records if "schema" in r.source_label.lower()]
        if schema_records:
            return schema_records[0]

        # Otherwise, pick the record with the most non-empty fields
        def completeness(r: NAPRecordSchema) -> int:
            return sum(1 for v in (r.raw_name, r.raw_address, r.raw_phone) if v)

        return max(records, key=completeness)

    def _compute_mismatches(
        self,
        canonical: NAPRecordSchema,
        records: Sequence[NAPRecordSchema],
    ) -> List[NAPMismatchRow]:
        """Compare all records against canonical NAP and find mismatches."""
        mismatches: List[NAPMismatchRow] = []

        for record in records:
            if record.source_label == canonical.source_label:
                continue

            # Name comparison
            if canonical.raw_name and record.raw_name:
                sim = _token_set_ratio(canonical.raw_name, record.raw_name)
                if sim < self.fuzzy_threshold:
                    mismatches.append(NAPMismatchRow(
                        field_name="name",
                        source_label=record.source_label,
                        expected_canonical=canonical.raw_name,
                        found_value=record.raw_name,
                        fuzzy_similarity=sim,
                    ))

            # Address comparison
            if canonical.normalized_address and record.normalized_address:
                sim = _token_set_ratio(
                    canonical.normalized_address, record.normalized_address,
                )
                if sim < self.fuzzy_threshold:
                    mismatches.append(NAPMismatchRow(
                        field_name="address",
                        source_label=record.source_label,
                        expected_canonical=canonical.raw_address,
                        found_value=record.raw_address,
                        fuzzy_similarity=sim,
                    ))

            # Phone comparison (exact E.164 match)
            if canonical.normalized_phone_e164 and record.normalized_phone_e164:
                if canonical.normalized_phone_e164 != record.normalized_phone_e164:
                    mismatches.append(NAPMismatchRow(
                        field_name="phone",
                        source_label=record.source_label,
                        expected_canonical=canonical.normalized_phone_e164,
                        found_value=record.normalized_phone_e164 or record.raw_phone,
                        fuzzy_similarity=0.0,
                    ))

        return mismatches

    def audit(
        self,
        job_id: UUID,
        nap_records: Sequence[NAPRecordSchema],
        local_schema: Optional[Dict] = None,
        page_title: str = "",
        h1_text: str = "",
        city_name: str = "",
    ) -> LocalSEOResult:
        """
        Run full local SEO audit: NAP consistency, schema validation,
        city keyword checks.

        methodology.md §13: NAP score = share of (field × source) pairs
        equal to canonical value, with fuzzy matching (token-set ratio ≥ 90).
        """
        records = list(nap_records)
        canonical = self._select_canonical(records)

        # NAP consistency score
        if canonical and len(records) > 1:
            mismatches = self._compute_mismatches(canonical, records)
            total_comparisons = (len(records) - 1) * 3  # 3 fields per record
            matching_pairs = max(0, total_comparisons - len(mismatches))
            nap_score = round(
                (matching_pairs / max(1, total_comparisons)) * 100.0, 1,
            )
        else:
            mismatches = []
            nap_score = 100.0 if canonical else 0.0

        # LocalBusiness schema validation
        schema_valid = False
        missing_fields: List[str] = []
        if local_schema:
            schema_valid, missing_fields = validate_local_business_schema(local_schema)

        # City keyword check
        city_in_title_h1 = False
        if city_name:
            city_lower = city_name.lower()
            city_in_title_h1 = (
                city_lower in page_title.lower()
                or city_lower in h1_text.lower()
            )

        return LocalSEOResult(
            job_id=job_id,
            nap_consistency_score=nap_score,
            canonical_nap=canonical,
            records=records,
            mismatches=mismatches,
            local_business_schema_valid=schema_valid,
            local_schema_missing_fields=missing_fields,
            city_keywords_in_title_h1=city_in_title_h1,
            evidence_label=EvidenceLabel.RULE,
        )

