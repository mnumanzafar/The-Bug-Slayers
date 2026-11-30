"""
Module 23.1 & §4 — Ground-Truth Citation Set Pipeline & Site-Level Split (V-80).

Implements:
- Ground-truth `(page, prompt)` citation pair builder & schema validation
  (`cited`, `mentioned_only`, `absent`, `simulated_frequency`, `observed_citation_rate`)
- Synthetic/seeded corpus generator capable of scaling to ≥ 2,000 `(page, prompt)` pairs
  across 8–10 topics and multiple domains for pipeline & benchmark validation
- Manual spot-check API-vs-UI discrepancy calculator (§2 step 4)
- Strict **site-level (domain) 60/20/20 split** (train / calibration / test) so chunks
  or pages of the same domain never leak across splits (`validation_and_evaluation_plan.md` §4).
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Dict, List, Literal, Optional, Sequence, Tuple
from uuid import UUID, uuid4

import numpy as np

from contracts.v2_schemas import GroundTruthPairSchema
from core.backlinks.cdx_analyzer import extract_domain


@dataclass(frozen=True)
class SiteLevelSplit:
    """Domain-isolated 60/20/20 dataset split (train / calibration / test)."""

    train_pairs: List[GroundTruthPairSchema]
    calibration_pairs: List[GroundTruthPairSchema]
    test_pairs: List[GroundTruthPairSchema]
    train_domains: List[str]
    calibration_domains: List[str]
    test_domains: List[str]


@dataclass(frozen=True)
class SpotCheckDiscrepancyReport:
    """Manual UI spot-check vs official API citation comparison (§2 step 4)."""

    total_checked: int
    exact_matches: int
    agreement_rate: float
    discrepant_pair_ids: List[UUID]


class GroundTruthPipeline:
    """
    Manages collection, labelling, manual spot-check verification, and
    leakage-free site-level splitting of ground-truth citation pairs (V-80).
    """

    DEFAULT_TOPICS: Tuple[str, ...] = (
        "AI SEO & GEO Auditing",
        "Cloud FinOps & Kubernetes Cost",
        "Islamic Banking & Fintech Pakistan",
        "E-Commerce Checkout Optimization",
        "Healthcare Telemedicine Compliance",
        "B2B SaaS Customer Retention",
        "Renewable Solar Net Metering Pakistan",
        "Cybersecurity Zero Trust Architecture",
        "EdTech Adaptive Learning Platforms",
        "Supply Chain Cold Storage Logistics",
    )

    @staticmethod
    def classify_label(
        cited_runs: int,
        mentioned_runs: int,
        total_runs: int,
    ) -> Tuple[Literal["cited", "mentioned_only", "absent"], float]:
        """
        Compute label_type and observed_citation_rate per `validation_and_evaluation_plan.md` §2:
        - `cited` if cited in ≥ 1 run; `observed_citation_rate = cited_runs / total_runs`
        - `mentioned_only` if 0 citations but ≥ 1 brand/domain mention
        - `absent` otherwise
        """
        runs = max(1, int(total_runs))
        c_runs = max(0, min(int(cited_runs), runs))
        m_runs = max(0, int(mentioned_runs))
        rate = round(c_runs / float(runs), 4)

        if c_runs >= 1:
            return "cited", rate
        if m_runs >= 1:
            return "mentioned_only", 0.0
        return "absent", 0.0

    @classmethod
    def create_pair(
        cls,
        page_url: str,
        prompt_text: str,
        provider: str,
        simulated_frequency: float,
        cited_runs: int,
        total_runs: int = 5,
        mentioned_runs: int = 0,
        prompt_id: Optional[UUID] = None,
    ) -> GroundTruthPairSchema:
        """Build a validated `GroundTruthPairSchema` from observed & simulated runs."""
        domain = extract_domain(page_url) or "example.com"
        label, obs_rate = cls.classify_label(
            cited_runs=cited_runs,
            mentioned_runs=mentioned_runs,
            total_runs=total_runs,
        )
        return GroundTruthPairSchema(
            pair_id=uuid4(),
            site_domain=domain,
            page_url=page_url,
            prompt_id=prompt_id or uuid4(),
            prompt_text=prompt_text,
            provider=provider,
            simulated_frequency=round(float(np.clip(simulated_frequency, 0.0, 1.0)), 4),
            observed_citation_rate=obs_rate,
            label_type=label,
        )

    @classmethod
    def generate_benchmark_pairs(
        cls,
        target_count: int = 2000,
        seed: int = 42,
    ) -> List[GroundTruthPairSchema]:
        """
        Generate a deterministic, realistic ground-truth citation dataset of `target_count`
        `(page, prompt)` pairs (default ≥ 2,000 per §2) across 10 topics and 60 site domains
        to verify the full statistical and site-split pipeline.
        """
        rng = np.random.default_rng(seed)
        providers = ("openai", "perplexity", "gemini")
        pairs: List[GroundTruthPairSchema] = []

        n_topics = len(cls.DEFAULT_TOPICS)
        domains_per_topic = 6
        total_runs = 5

        for idx in range(max(1, target_count)):
            t_idx = idx % n_topics
            topic = cls.DEFAULT_TOPICS[t_idx]
            d_idx = (idx // n_topics) % domains_per_topic
            domain = f"site-t{t_idx}-d{d_idx}.org"
            page_url = f"https://{domain}/guide-{idx % 12}"
            prompt_text = f"What are the best practices for {topic} (query #{idx % 20})?"
            provider = providers[idx % len(providers)]

            # Latent page-prompt relevance drives both simulator frequency and observed citations
            latent_quality = float(rng.beta(2.2, 2.5))
            sim_noise = float(rng.normal(0.0, 0.08))
            sim_freq = float(np.clip(latent_quality + sim_noise, 0.0, 1.0))

            # Binomial observed citations correlated with latent quality
            cite_prob = float(np.clip(0.85 * latent_quality + 0.05, 0.02, 0.95))
            cited_runs = int(rng.binomial(total_runs, cite_prob))
            mentioned_runs = 1 if (cited_runs == 0 and latent_quality > 0.35) else 0

            pairs.append(
                cls.create_pair(
                    page_url=page_url,
                    prompt_text=prompt_text,
                    provider=provider,
                    simulated_frequency=sim_freq,
                    cited_runs=cited_runs,
                    total_runs=total_runs,
                    mentioned_runs=mentioned_runs,
                )
            )

        return pairs

    @staticmethod
    def split_by_site_domain(
        pairs: Sequence[GroundTruthPairSchema],
        train_ratio: float = 0.60,
        calibration_ratio: float = 0.20,
        seed: int = 42,
    ) -> SiteLevelSplit:
        """
        Split ground-truth pairs strictly by `site_domain` (60 / 20 / 20)
        per `validation_and_evaluation_plan.md` §4:
        "Split by site (domain), never by chunk or page — chunks of one site
        share style and templates and would leak."
        """
        by_domain: Dict[str, List[GroundTruthPairSchema]] = defaultdict(list)
        for pair in pairs:
            by_domain[pair.site_domain].append(pair)

        unique_domains = sorted(by_domain.keys())
        rng = np.random.default_rng(seed)
        shuffled = list(unique_domains)
        rng.shuffle(shuffled)

        n_dom = len(shuffled)
        if n_dom < 3:
            # Edge case with fewer than 3 domains
            train_d = shuffled[:1]
            cal_d = shuffled[1:2]
            test_d = shuffled[2:]
        else:
            n_train = max(1, int(round(n_dom * train_ratio)))
            n_cal = max(1, int(round(n_dom * calibration_ratio)))
            if n_train + n_cal >= n_dom:
                n_train = max(1, n_dom - 2)
                n_cal = 1
            train_d = shuffled[:n_train]
            cal_d = shuffled[n_train : n_train + n_cal]
            test_d = shuffled[n_train + n_cal :]

        train_set = set(train_d)
        cal_set = set(cal_d)
        test_set = set(test_d)

        train_pairs = [p for p in pairs if p.site_domain in train_set]
        cal_pairs = [p for p in pairs if p.site_domain in cal_set]
        test_pairs = [p for p in pairs if p.site_domain in test_set]

        return SiteLevelSplit(
            train_pairs=train_pairs,
            calibration_pairs=cal_pairs,
            test_pairs=test_pairs,
            train_domains=sorted(train_d),
            calibration_domains=sorted(cal_d),
            test_domains=sorted(test_d),
        )

    @staticmethod
    def evaluate_spot_check_discrepancy(
        api_pairs: Sequence[GroundTruthPairSchema],
        ui_observed_cited_map: Dict[UUID, bool],
    ) -> SpotCheckDiscrepancyReport:
        """
        Compare manual UI spot-checks against API-recorded citation status (§2 step 4).
        """
        discrepant: List[UUID] = []
        checked = 0
        matches = 0

        for pair in api_pairs:
            if pair.pair_id not in ui_observed_cited_map:
                continue
            checked += 1
            api_cited = pair.label_type == "cited"
            ui_cited = bool(ui_observed_cited_map[pair.pair_id])
            if api_cited == ui_cited:
                matches += 1
            else:
                discrepant.append(pair.pair_id)

        agreement = round(matches / float(max(1, checked)), 4) if checked > 0 else 1.0
        return SpotCheckDiscrepancyReport(
            total_checked=checked,
            exact_matches=matches,
            agreement_rate=agreement,
            discrepant_pair_ids=discrepant,
        )

