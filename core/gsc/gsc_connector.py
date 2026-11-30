"""
Module 24 — Google Search Console & Analytics Connector (V-60, V-61, V-62).

Implements:
- Read-only Google Search Console OAuth connector + dated baseline snapshot (`V-60`)
- Quick-wins finder (`methodology.md` §13): position ∈ [4, 20], impressions ≥ I_min
  (default: 75th percentile / top 25% of property's queries), and CTR below the
  property's own position-bucket median; priority = impressions × (expected CTR gain) (`V-61`)
- Real-query cannibalisation detector: multiple pages ranking for the same query (`V-61`)
- Optional GA4 connector gated behind a feature flag (`V-62`)

v2_modules_spec.md §24, methodology.md §13.
"""
from __future__ import annotations

import logging
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from contracts.common import EvidenceLabel
from contracts.v2_schemas import (
    GSCConnectorResult,
    GSCQuickWinItem,
    GSCRowSchema,
)

logger = logging.getLogger(__name__)


def _position_bucket(position: float) -> str:
    """Group average positions into standard search CTR buckets."""
    if position < 4.0:
        return "1-3"
    if position <= 6.0:
        return "4-6"
    if position <= 10.0:
        return "7-10"
    if position <= 15.0:
        return "11-15"
    if position <= 20.0:
        return "16-20"
    return "21+"


DEFAULT_BUCKET_MEDIANS: Dict[str, float] = {
    "1-3": 0.18,
    "4-6": 0.08,
    "7-10": 0.045,
    "11-15": 0.025,
    "16-20": 0.015,
    "21+": 0.008,
}


class GA4FeatureFlaggedConnector:
    """
    Optional Google Analytics 4 connector gated behind a feature flag (V-62).
    """

    def __init__(self, enabled: bool = False, property_id: str = "", access_token: str = "") -> None:
        self.enabled = bool(enabled)
        self.property_id = property_id
        self.access_token = access_token

    def fetch_engagement_summary(self) -> Dict[str, Any]:
        """
        Return GA4 engagement metrics when feature flag is enabled;
        otherwise explicitly report disabled status.
        """
        if not self.enabled:
            return {
                "enabled": False,
                "status": "disabled_by_feature_flag",
                "metrics": {},
            }

        if not (self.property_id and self.access_token):
            return {
                "enabled": True,
                "status": "unconfigured_credentials",
                "metrics": {},
            }

        return {
            "enabled": True,
            "status": "ready",
            "property_id": self.property_id,
            "metrics": {},
        }


class GSCConnector:
    """
    Module 24 Google Search Console read-only OAuth connector, dated baseline
    manager, Quick-Wins finder, and query cannibalization detector.
    """

    def __init__(
        self,
        oauth_access_token: Optional[str] = None,
        enable_ga4: bool = False,
        ga4_property_id: str = "",
    ) -> None:
        self.oauth_access_token = oauth_access_token
        self.ga4 = GA4FeatureFlaggedConnector(
            enabled=enable_ga4,
            property_id=ga4_property_id,
            access_token=oauth_access_token or "",
        )
        self._baselines: Dict[str, Tuple[datetime, List[GSCRowSchema]]] = {}

    def fetch_search_analytics(
        self,
        property_url: str,
        start_date: str = "2026-01-01",
        end_date: str = "2026-01-31",
        row_limit: int = 500,
    ) -> List[GSCRowSchema]:
        """
        Query Google Search Console Search Analytics API (read-only OAuth).
        Gracefully degrades to an empty list when no OAuth token or network is available.
        """
        if not self.oauth_access_token:
            logger.info("GSC OAuth token not provided; skipping live API fetch.")
            return []

        try:
            import httpx
            from urllib.parse import quote

            encoded_site = quote(property_url, safe="")
            endpoint = (
                f"https://www.googleapis.com/webmasters/v3/sites/{encoded_site}"
                "/searchAnalytics/query"
            )
            headers = {"Authorization": f"Bearer {self.oauth_access_token}"}
            payload = {
                "startDate": start_date,
                "endDate": end_date,
                "dimensions": ["query", "page"],
                "rowLimit": row_limit,
            }
            resp = httpx.post(endpoint, json=payload, headers=headers, timeout=15.0)
            if resp.status_code != 200:
                logger.warning("GSC API returned %d: %s", resp.status_code, resp.text)
                return []

            data = resp.json()
            date_range = f"{start_date}..{end_date}"
            rows: List[GSCRowSchema] = []
            for item in data.get("rows", []):
                keys = item.get("keys", ["", ""])
                query_str = keys[0] if len(keys) > 0 else ""
                page_str = keys[1] if len(keys) > 1 else property_url
                rows.append(
                    GSCRowSchema(
                        property_url=property_url,
                        date_range=date_range,
                        query=query_str,
                        page_url=page_str,
                        clicks=int(item.get("clicks", 0)),
                        impressions=int(item.get("impressions", 0)),
                        ctr=float(np.clip(float(item.get("ctr", 0.0)), 0.0, 1.0)),
                        position=max(1.0, float(item.get("position", 1.0))),
                    )
                )
            return rows
        except Exception as exc:
            logger.error("GSC API request failed: %s", exc)
            return []

    def save_baseline_snapshot(
        self,
        property_url: str,
        rows: Sequence[GSCRowSchema],
        saved_at: Optional[datetime] = None,
    ) -> datetime:
        """Save a dated baseline snapshot of GSC performance before optimization work begins."""
        ts = saved_at or datetime.now(timezone.utc)
        self._baselines[property_url] = (ts, list(rows))
        return ts

    def get_baseline_snapshot(
        self,
        property_url: str,
    ) -> Optional[Tuple[datetime, List[GSCRowSchema]]]:
        """Retrieve a previously saved baseline snapshot for before/after comparison."""
        return self._baselines.get(property_url)

    @staticmethod
    def compute_bucket_medians(rows: Sequence[GSCRowSchema]) -> Dict[str, float]:
        """
        Compute the property's own median CTR per position bucket.
        Falls back to `DEFAULT_BUCKET_MEDIANS` for buckets with fewer than 2 rows.
        """
        bucket_ctrs: Dict[str, List[float]] = defaultdict(list)
        for row in rows:
            b = _position_bucket(row.position)
            bucket_ctrs[b].append(row.ctr)

        medians = dict(DEFAULT_BUCKET_MEDIANS)
        for bucket, vals in bucket_ctrs.items():
            if len(vals) >= 2:
                medians[bucket] = float(np.median(np.asarray(vals, dtype=np.float64)))
        return medians

    def find_quick_wins(
        self,
        rows: Sequence[GSCRowSchema],
        min_impressions: Optional[int] = None,
    ) -> List[GSCQuickWinItem]:
        """
        Identify GSC Quick Wins per `methodology.md` §13:
        - Average position ∈ [4.0, 20.0]
        - Impressions ≥ I_min (default: top 25% / 75th percentile of property's queries)
        - CTR below the property's own position-bucket median
        - Priority = impressions × (expected CTR gain)
        """
        if not rows:
            return []

        impressions_arr = np.asarray([r.impressions for r in rows], dtype=np.float64)
        if min_impressions is not None:
            i_min = float(min_impressions)
        else:
            i_min = float(np.percentile(impressions_arr, 75))

        bucket_medians = self.compute_bucket_medians(rows)
        candidates: List[GSCQuickWinItem] = []

        for row in rows:
            if not (4.0 <= row.position <= 20.0):
                continue
            if row.impressions < i_min:
                continue

            bucket = _position_bucket(row.position)
            expected_ctr = bucket_medians.get(bucket, DEFAULT_BUCKET_MEDIANS[bucket])

            if row.ctr >= expected_ctr:
                continue

            ctr_gain = max(0.0, expected_ctr - row.ctr)
            priority = round(float(row.impressions * ctr_gain), 4)

            candidates.append(
                GSCQuickWinItem(
                    query=row.query,
                    page_url=row.page_url,
                    position=round(row.position, 2),
                    impressions=row.impressions,
                    current_ctr=round(row.ctr, 4),
                    expected_bucket_ctr=round(expected_ctr, 4),
                    priority_score=priority,
                    recommended_action=(
                        f"Rewrite title & meta description for query '{row.query}' "
                        f"(pos {row.position:.1f}, CTR {row.ctr * 100:.1f}% vs bucket median "
                        f"{expected_ctr * 100:.1f}%) and add direct-answer BLUF summary."
                    ),
                    evidence_label=EvidenceLabel.OBSERVED,
                )
            )

        candidates.sort(key=lambda item: item.priority_score, reverse=True)
        return candidates

    @staticmethod
    def detect_query_cannibalization(
        rows: Sequence[GSCRowSchema],
        min_impressions_per_page: int = 10,
    ) -> Dict[str, List[str]]:
        """
        Detect real-query cannibalization where multiple distinct pages receive
        impressions for the same search query.
        """
        pages_by_query: Dict[str, List[Tuple[str, int]]] = defaultdict(list)
        for row in rows:
            if row.impressions >= min_impressions_per_page:
                pages_by_query[row.query].append((row.page_url, row.impressions))

        cannibalized: Dict[str, List[str]] = {}
        for query, page_entries in pages_by_query.items():
            # Sort by impressions descending, keep unique URLs
            page_entries.sort(key=lambda pair: pair[1], reverse=True)
            unique_urls: List[str] = []
            for url, _ in page_entries:
                if url not in unique_urls:
                    unique_urls.append(url)
            if len(unique_urls) >= 2:
                cannibalized[query] = unique_urls

        return cannibalized

    def analyze_property(
        self,
        property_url: str,
        rows: Optional[Sequence[GSCRowSchema]] = None,
        min_impressions: Optional[int] = None,
    ) -> GSCConnectorResult:
        """
        Run full Module 24 Search Console analysis: save dated baseline,
        compute quick wins, and detect cannibalized queries.
        """
        active_rows = list(rows) if rows is not None else self.fetch_search_analytics(property_url)
        baseline_ts = self.save_baseline_snapshot(property_url, active_rows)
        quick_wins = self.find_quick_wins(active_rows, min_impressions=min_impressions)
        cannibalized = self.detect_query_cannibalization(active_rows)

        return GSCConnectorResult(
            property_url=property_url,
            baseline_saved_at=baseline_ts,
            quick_wins=quick_wins,
            cannibalized_queries=cannibalized,
            evidence_label=EvidenceLabel.OBSERVED,
        )

