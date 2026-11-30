# Validation & Evaluation Plan (Module 23 + NIAI Curriculum Alignment)

**Why this document exists:** In v1, the LightGBM scorer is trained on labels produced by our own simulator, and SHAP explains that scorer. Without outside evidence this is *circular* — we would be measuring how well the model imitates our simulator, not how real AI engines behave. v2 closes the loop with real observations, calibrated uncertainty, honest reporting, and full mapping against the NIAI AI/ML curriculum.

---

## 1. Claims We Will Make — and the Evidence Required

| Claim | Evidence required | Metric / target (report actuals even if lower) |
|---|---|---|
| "Simulated retrieval frequency tracks real AI citation behaviour" | Ground-truth citation set (§2) | Spearman ρ between simulated frequency and observed citation rate per (page, prompt); report ρ with bootstrap CI |
| "The ML scorer predicts citation-worthiness" | Same set, site-level split (§4) | AUROC, PR-AUC, calibration (ECE) on held-out **sites** |
| "Scores come with honest uncertainty" | Conformal prediction on held-out set | Empirical coverage within ±3 points of the 90% target |
| "Our checks detect real defects" | Defect-injection benchmark (§5) | Precision, recall, F1 per check; deterministic checks target ≥ 0.9/0.9 |
| "Competitor discovery finds relevant competitors" | Human relevance judgements on 10 seed sites | Precision@5, Precision@10 by two raters; Cohen's κ for agreement |
| "Brand Truth classifies claims correctly" | 100+ hand-labelled claims | Macro-F1; confusion matrix |
| "AI-likeness band is informative and fair" | Labelled human/LLM corpus incl. non-native English & Urdu | AUROC; **false-positive rate on human text, reported per subgroup** |
| "Tactic Lab lifts are real" | Re-simulation with fixed seeds and a negative control | Δ frequency with bootstrap CI; control tactic must not show a significant lift |
| "Hybrid + rerank beats single methods" | Ablation grid (§6) | NDCG@10, Recall@5, MRR on a labelled retrieval set |
| "Urdu support works" | ≥ 100 team-written Urdu query–passage pairs (bootstrapped by translated Urdu MS MARCO, §13) | Recall@5 per embedding model |

---

## 2. Ground-Truth Citation Set (the key fix)

**Goal:** a small but real dataset of *what AI systems actually cited*.

**Collection protocol**
1. Choose **8–10 topics** across different industries (include Pakistan-relevant ones) and **5–8 pages** per topic that compete for the topic.
2. Write **10–15 prompts per topic** (informational, comparison, transactional).
3. Run each prompt against ≥ 2 providers via official APIs (M14) with `n = 3–5` runs; where a provider returns citations, store them. Where it does not, record brand/domain mentions and mark the label `mention-only`.
4. Add a **manual spot-check** layer: two team members check 10% of runs through the provider's normal interface and compare with the API result (documents API-vs-UI discrepancy).
5. Store: prompt, provider, model/version, timestamp, answer text, cited URLs, mentioned domains, run index.
6. Label each (page, prompt) pair: `cited` (in ≥ 1 run), `citation_rate` (cited runs / runs), `mentioned_only`, `absent`.

**Size target:** ≥ 2,000 (page, prompt) pairs by end of Week 2; grow during Weeks 3–4.

**Caveats we state in the report:** providers change models and retrieval without notice; results are a dated snapshot; API behaviour can differ from the consumer UI; small-sample uncertainty is quantified, not hidden.

---

## 3. Fixing the Circularity

| Layer | Labels | Use |
|---|---|---|
| Weak supervision | Simulator labels (retrieved / not retrieved) — cheap, abundant | Pre-train the LightGBM scorer |
| Real supervision | Ground-truth citation labels (§2) | Fine-tune / stack, **calibrate**, and **evaluate** |
| Baseline | Heuristic weighted score (v1 §3.2) | Floor for comparison — the ML scorer must beat it on real labels to be shown as "ML" |

**Rule:** a score is displayed as *ML-predicted* only if the model beats the heuristic baseline on held-out real labels; otherwise the UI shows the baseline and says so.

---

## 4. Splits, Leakage Control, Reproducibility

- **Split by site (domain), never by chunk or page** — chunks of one site share style and templates and would leak.
- Stratify by industry and site size. Typical split: 60 / 20 / 20 (train / calibration / test); the calibration set is used only for isotonic calibration and conformal quantiles.
- Fix random seeds; store config hashes; log every experiment (MLflow or a simple JSON/CSV experiment log) with model versions, prompt-set version, provider versions and dates.
- Never tune thresholds on the test set. Report test numbers once, at the end.

---

## 5. Defect-Injection Benchmark ("Auditor Audit")

**Idea:** start from clean, known-good pages and **inject known defects**, then check that the auditor finds exactly those.

| Defect family | Examples of injections |
|---|---|
| Indexability | add `noindex`, `Disallow: /`, remove sitemap line, put 404 URL in sitemap |
| Canonical/dup | wrong canonical, canonical to redirect, duplicate titles, parameter duplicates |
| Redirects | 3-hop chain, loop, 302 for permanent move |
| Status | internal link to 404, soft-404 template |
| Structure | orphan page, click depth 5, generic anchors |
| Headings | zero/multiple H1, skipped levels |
| Schema | missing required property, content mismatch, invalid JSON |
| Images | oversize PNG, missing alt, lazy-loaded hero |
| Rendering | content only after JS |
| AEO | remove FAQ schema, bury answer in paragraph 6 |

Generate ≥ 300 fixtures (clean + defective) with a manifest of ground-truth defects. Metrics per check: precision, recall, F1, and a confusion matrix. Results appear on Page 21 and in the final report. **Failures are published, not hidden** — each failure becomes a tracked bug.

---

## 6. Retrieval Ablation Grid

| Factor | Levels |
|---|---|
| Retriever | BM25, Dense, Hybrid (RRF), **Joint Dense-Sparse (JEV/BGE-M3)** |
| Reranker | none, cross-encoder |
| Query mode | original, templates, LLM variations, HyDE, fan-out |
| Chunking | fixed-size, heading-aware |
| Embedding model | `bge-small-en`, `bge-m3` (joint dense-sparse), multilingual model (for Urdu set) |

Evaluate on a labelled retrieval set (queries with relevant chunks marked) using NDCG@10, Recall@5, MRR. Run with ≥ 3 seeds; report mean ± SD. The default pipeline shipped in the product is the best on this grid, not the one we assumed.

---

## 7. Conformal Prediction (uncertainty on scores)

1. Train scorer on the training split; compute residuals/nonconformity on the **calibration split**.
2. For a target coverage of 90%, take the corresponding quantile of nonconformity scores.
3. For a new page, output `score ± interval`. Check empirical coverage on the test split.
4. UI shows e.g. "GEO readiness 62 (likely range 55–69)". Wide intervals trigger a visible "low confidence" note.

---

## 8. Industry Benchmark Corpus & Report

- **Sampling:** 300–500 public sites, stratified by industry and size, with a Pakistan-focused subset; collect only what robots.txt allows, at polite rates, with a descriptive user-agent.
- **Computed:** all deterministic checks, Site Health Score, raw-vs-rendered parity, schema coverage, AI-bot robots policy, llms.txt presence, AI-likeness band distribution.
- **Outputs:** percentile tables (so any audit can say "better than 70% of audited sites in your industry"), and a short report — *State of GEO Readiness* — with methodology, limits and sampling bias stated up front.
- **Ethics:** store derived metrics, not full page copies; no personal data; honour removal requests; do not publish per-site scores for small businesses without consent.

---

## 9. Human Evaluation

- **Recommendation usefulness:** 3 raters score 30 recommendations (1–5) for clarity, correctness, actionability; report mean and agreement.
- **Report readability:** 5 non-technical readers rate the executive summary.
- **LLM-as-judge** may supplement but never replaces human ratings; report both and any disagreement.

---

## 10. Reporting Rules (apply to every score in the product)

1. Label **Observed / Simulated / Rule / Model estimate**.
2. Show uncertainty where available.
3. Show sample sizes (`n` prompts, `n` runs, `n` pages).
4. Date-stamp every external observation and name the provider/model version.
5. Never claim ranking guarantees, causality from correlation, or a precise "% AI-written".
6. Publish known limitations on the Methodology page (Page 8) and in the Final Report.

---

## 11. Schedule (Week references per `team_plan.md` v2)

| When | Validation work |
|---|---|
| Week 1 | Fix protocol; choose topics/pages; build prompt sets; start defect fixtures; benchmark script for RAM/latency |
| Week 2 | First ground-truth runs; ≥ 2,000 pairs; start benchmark-corpus crawl (overnight batch) |
| Week 3 | Train/calibrate scorer; conformal intervals; ablation grid; AI-likeness labelled set; Brand Truth labels |
| Week 4 | Final test-set evaluation (once); defect-bench results; benchmark percentiles; human evaluation; write the evaluation chapter |

---

## 12. NIAI Course Module Mapping (v2.1)

How the evaluation work above covers the NIAI AI/ML curriculum. All results follow the Reporting Rules (§10): the winner is whatever wins on held-out **sites**, not what we assumed.

| NIAI module | Where it is used | What we do |
|---|---|---|
| **Module 4 — Supervised Learning & Model Comparison** | ML scorer (§3, §4) | Benchmark **Logistic Regression, SVM, Decision Tree, Random Forest and LightGBM** on the chunk-retrievability features; report AUROC, PR-AUC, F1 and ECE. LightGBM is the planned default (fast, strong on tabular features, SHAP-friendly) and is kept **only if it wins** on held-out sites; otherwise the winning model is shipped. |
| **Module 5 — Deep Learning / Transfer Learning** | Query intent (M3), AI-likeness (M16) | Fine-tune a small `DistilBERT` / `MiniLM` classification head (dropout p = 0.2, learning-rate warm-up). For M16 it is compared against the existing signal-based logistic model (S1–S7); the better *calibrated* model with the lower human false-positive rate is used. |
| **Module 6 — Unsupervised Learning** | Topic clusters (M9), Prompt Universe (M14.1) | **K-Means and HDBSCAN** on 384-dim BGE embeddings; **UMAP / PCA** to 2-D for cluster maps in the React SPA; report silhouette score per method. |
| **Module 9 — Model Optimization** | Embedders, rerankers, classifiers | Export to **ONNX Runtime** with **INT8 dynamic quantization**; report RAM, latency and the accuracy change (Recall@5 / AUROC) vs FP32. Quantized models are used only if the accuracy drop is within a documented tolerance. |

---

## 13. Scope Relief for Manual Labelling (v2.1)

- **Defect fixtures (§5):** the ≥ 300 fixtures are produced by an **automated DOM-mutation script** (`core/validation/defect_bench/`) that applies each injection to clean pages and writes the ground-truth manifest — no hand-editing of HTML.
- **AI-likeness (English):** bootstrap from open benchmarks **HC3** and **RAID**, plus the team's own labelled samples. These benchmarks are English/Chinese only, so the **non-native English and Urdu subgroups still need team-collected human text** for the per-subgroup false-positive rate (§1).
- **Urdu retrieval:** MIRACL and the official mMARCO release do **not** include Urdu. For bootstrapping use a community machine-translated Urdu MS MARCO (e.g. Hugging Face `Mavkif/urdu-msmarco-dataset`; verify licence before use). Because translated data can be unnatural, the **≥ 100 team-written Urdu query–passage pairs remain the evaluation set**; translated data is used for development/tuning only.
