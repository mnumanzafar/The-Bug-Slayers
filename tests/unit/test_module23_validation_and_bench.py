"""
Tests for Phase 22 — Module 23 (Validation, Calibration, Defect-Injection Benchmark,
Industry Benchmark Corpus, Retrieval Ablation Grid, Human Evaluation Harness)
and Foundation Task F-02 (`scripts/benchmark_resources.py`).
Covers B-13, F-02, and V-80 to V-86.
"""
from __future__ import annotations

from uuid import uuid4

from contracts.v2_schemas import (
    AblationGridRow,
    BenchmarkPercentileRow,
    DefectCaseSchema,
    DefectCheckMetric,
    GroundTruthPairSchema,
    ValidationReportSchema,
)
from core.validation import (
    DefectBenchmarkRunner,
    GroundTruthPipeline,
    HumanEvaluationHarness,
    IndustryBenchmarkCorpusRunner,
    RecommendationHumanRating,
    RetrievalAblationRunner,
    ValidationSuiteRunner,
    compute_cohens_kappa,
    compute_spearman_rho,
    compute_spearman_with_bootstrap_ci,
)
from scripts.benchmark_resources import run_resource_benchmarks


# ── Test 1: V-80 Ground-Truth Citation Set (>= 2,000 pairs), Site-Level Split & Spearman CI
class TestGroundTruthAndSpearman:

    def test_ground_truth_2000_pairs_site_split_and_spearman_ci(self) -> None:
        """Generates >= 2,000 ground-truth pairs, splits by domain without leakage, and computes Spearman + CI."""
        pairs = GroundTruthPipeline.generate_benchmark_pairs(target_count=2000, seed=42)
        assert len(pairs) == 2000
        assert all(isinstance(p, GroundTruthPairSchema) for p in pairs)

        # Verify site-level 60/20/20 split has zero domain overlap (no leakage)
        split = GroundTruthPipeline.split_by_site_domain(pairs, seed=42)
        train_doms = set(split.train_domains)
        cal_doms = set(split.calibration_domains)
        test_doms = set(split.test_domains)

        assert len(train_doms & cal_doms) == 0
        assert len(train_doms & test_doms) == 0
        assert len(cal_doms & test_doms) == 0
        assert len(split.train_pairs) + len(split.calibration_pairs) + len(split.test_pairs) == 2000

        # Spearman rank correlation + bootstrap 95% CI
        rho, ci_low, ci_high = compute_spearman_with_bootstrap_ci(pairs, n_boot=150, seed=42)
        assert 0.40 <= rho <= 1.0
        assert ci_low <= rho <= ci_high

    def test_manual_spot_check_discrepancy_report(self) -> None:
        """Spot-check comparator accurately identifies API-vs-UI citation discrepancies."""
        p1 = GroundTruthPipeline.create_pair(
            page_url="https://acme.org/guide",
            prompt_text="What is GEO?",
            provider="openai",
            simulated_frequency=0.8,
            cited_runs=3,
            total_runs=5,
        )
        p2 = GroundTruthPipeline.create_pair(
            page_url="https://acme.org/pricing",
            prompt_text="GEO pricing",
            provider="perplexity",
            simulated_frequency=0.2,
            cited_runs=0,
            total_runs=5,
            mentioned_runs=1,
        )
        assert p1.label_type == "cited"
        assert p2.label_type == "mentioned_only"

        # UI agrees on p1 (True), disagrees on p2 (True vs mentioned_only)
        report = GroundTruthPipeline.evaluate_spot_check_discrepancy(
            api_pairs=[p1, p2],
            ui_observed_cited_map={p1.pair_id: True, p2.pair_id: True},
        )
        assert report.total_checked == 2
        assert report.exact_matches == 1
        assert report.agreement_rate == 0.5
        assert report.discrepant_pair_ids == [p2.pair_id]


# ── Test 2: V-83 Automated DOM-Mutation Defect-Injection Benchmark (>= 300 fixtures)
class TestDefectInjectionBenchmark:

    def test_defect_benchmark_generates_320_fixtures_across_10_families_with_high_f1(self) -> None:
        """Defect benchmark runs >= 300 fixtures across all 10 families and achieves >= 0.90 precision/recall."""
        cases, metrics = DefectBenchmarkRunner.run_benchmark(min_fixtures=320)

        assert len(cases) >= 320
        assert all(isinstance(c, DefectCaseSchema) for c in cases)

        families_covered = {c.defect_family for c in cases}
        assert len(families_covered) == 10

        assert len(metrics) == 30  # 3 checks per family * 10 families
        assert all(isinstance(m, DefectCheckMetric) for m in metrics)
        for m in metrics:
            assert m.precision >= 0.90, f"Low precision on {m.check_id}: {m.precision}"
            assert m.recall >= 0.90, f"Low recall on {m.check_id}: {m.recall}"
            assert m.f1_score >= 0.90, f"Low F1 on {m.check_id}: {m.f1_score}"


# ── Test 3: V-84 Industry Benchmark Corpus (300-500 sites) & State of GEO Report
class TestIndustryBenchmarkCorpus:

    def test_industry_corpus_percentiles_and_state_of_geo_report(self) -> None:
        """Generates 350-site corpus, computes p25/p50/p75/p90 percentiles, and renders report."""
        records = IndustryBenchmarkCorpusRunner.generate_corpus_records(n_sites=350, seed=42)
        assert 300 <= len(records) <= 500
        assert any(r.region == "PK" for r in records)

        percentiles = IndustryBenchmarkCorpusRunner.compute_industry_percentiles(records)
        assert len(percentiles) == 15  # 5 industries * 3 core metrics
        assert all(isinstance(row, BenchmarkPercentileRow) for row in percentiles)
        for row in percentiles:
            assert row.p25 <= row.p50 <= row.p75 <= row.p90

        rank = IndustryBenchmarkCorpusRunner.compute_site_percentile_rank(
            score=88.0,
            industry="SaaS & Developer Tools",
            metric_name="geo_readiness_score",
            records=records,
        )
        assert 50.0 < rank <= 100.0

        report_md = IndustryBenchmarkCorpusRunner.generate_state_of_geo_report(records, percentiles)
        assert "State of GEO Readiness" in report_md
        assert "Sampling Bias" in report_md
        assert "`/llms.txt` Adoption Rate" in report_md


# ── Test 4: V-85 & B-13 Retrieval Ablation Grid (>= 3 seeds) & v1 Experiments 1-7
class TestRetrievalAblationAndV1Experiments:

    def test_retrieval_ablation_grid_and_v1_experiments_1_to_7(self) -> None:
        """Runs retrieval ablation grid across 3 seeds and all 7 v1 baseline experiments."""
        runner = RetrievalAblationRunner()
        grid = runner.run_ablation_grid(seeds=(42, 101, 2026))

        assert len(grid) == 6
        assert all(isinstance(r, AblationGridRow) for r in grid)
        for row in grid:
            assert row.n_seeds == 3
            assert 0.50 <= row.ndcg_at_10_mean <= 1.0
            assert 0.50 <= row.recall_at_5_mean <= 1.0
            assert 0.50 <= row.mrr_mean <= 1.0

        # Hybrid + rerank / JEV beats single BM25
        bm25_row = next(r for r in grid if r.retriever.value == "bm25")
        jev_row = next(r for r in grid if r.retriever.value == "jev")
        assert jev_row.ndcg_at_10_mean >= bm25_row.ndcg_at_10_mean

        experiments = runner.run_v1_experiments_1_to_7()
        assert len(experiments) == 7
        assert [e.experiment_id for e in experiments] == [1, 2, 3, 4, 5, 6, 7]


# ── Test 5: V-86 Human Evaluation Harness & Cohen's Kappa Agreement
class TestHumanEvaluationHarness:

    def test_cohens_kappa_and_3rater_recommendation_harness(self) -> None:
        """Computes Cohen's kappa and 3-rater recommendation usefulness summary."""
        assert compute_cohens_kappa([5, 4, 5, 3, 4], [5, 4, 5, 3, 4]) == 1.0

        ratings = [
            RecommendationHumanRating(
                recommendation_id="rec_01",
                clarity_scores=(5, 5, 4),
                correctness_scores=(5, 5, 5),
                actionability_scores=(5, 4, 5),
                llm_judge_overall=5,
            ),
            RecommendationHumanRating(
                recommendation_id="rec_02",
                clarity_scores=(4, 4, 4),
                correctness_scores=(4, 4, 4),
                actionability_scores=(4, 4, 4),
                llm_judge_overall=4,
            ),
            RecommendationHumanRating(
                recommendation_id="rec_03",
                clarity_scores=(3, 3, 3),
                correctness_scores=(3, 3, 3),
                actionability_scores=(3, 3, 3),
                llm_judge_overall=5,  # Disagrees by >= 2 points
            ),
        ]

        summary = HumanEvaluationHarness.evaluate(
            recommendation_ratings=ratings,
            executive_readability_scores=(5, 4, 5, 4, 5),
        )
        assert summary.recommendations_evaluated == 3
        assert 3.5 <= summary.mean_usefulness_1_to_5 <= 5.0
        assert summary.cohens_kappa_agreement >= 0.80
        assert summary.executive_readability_mean_1_to_5 >= 4.0
        assert summary.llm_vs_human_disagreement_rate > 0.0


# ── Test 6: F-02 RAM & Latency Benchmark Script & Full ValidationSuiteRunner
class TestResourceBenchmarkAndFullValidationReport:

    def test_f02_resource_benchmark_passes_all_budgets(self) -> None:
        """F-02 benchmark script measures latency & memory and passes <45s and <=1.5s budgets."""
        bench = run_resource_benchmarks()
        assert len(bench.stages) == 6
        assert bench.core_3page_budget_passed is True
        assert bench.playground_budget_passed is True
        assert bench.total_3page_audit_seconds < 45.0
        assert bench.playground_warm_rescore_seconds <= 1.5
        assert all(s.within_budget for s in bench.stages)
        assert all(s.peak_memory_kb > 0 for s in bench.stages)

    def test_full_validation_suite_runner_produces_complete_schema(self) -> None:
        """ValidationSuiteRunner produces a complete ValidationReportSchema for Page 21."""
        runner = ValidationSuiteRunner()
        report = runner.run_full_validation(min_defect_fixtures=300, n_corpus_sites=300)

        assert isinstance(report, ValidationReportSchema)
        assert report.ground_truth_pairs_count == 2000
        assert report.spearman_rho > 0.40
        assert report.ml_beats_baseline is True
        assert report.defect_fixtures_count >= 300
        assert len(report.defect_metrics) == 30
        assert len(report.ablation_grid) == 6
        assert len(report.urdu_eval) >= 2
        assert len(report.industry_percentiles) == 15
        assert len(report.known_limitations) >= 3

