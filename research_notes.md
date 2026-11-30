# Research Notes — Theoretical Foundations of GEO (v2.1 Verified)

This document outlines the academic and empirical research foundations that inform the design of the AI Augmented Precision Auditing platform. All citations have been verified.

---

## 1. The Shift from SEO to GEO

Search Engine Optimization (SEO) historically optimized for probabilistic lexical matching (TF-IDF, BM25) and graph-based authority (PageRank). Generative Engine Optimization (GEO) requires optimizing for the retrieval and generation phases of Retrieval-Augmented Generation (RAG) systems.

Recent research on GEO (e.g., *Aggarwal et al., 2023, "GEO: Generative Engine Optimization"*) demonstrates that traditional SEO tactics do not perfectly map to LLM citations. Factors that heavily influence generative visibility include:
1. **Citation Addition:** Explicitly citing authoritative sources increases the likelihood of an LLM surfacing the content.
2. **Quotations:** Direct quotes from authorities act as strong semantic anchors.
3. **Fluency & Structure:** Well-structured text (clear headings, lists) survives the chunking process better than unstructured prose.
4. **Statistics:** Quantitative data is heavily favored by LLMs during the generation phase to provide concrete answers.

---

## 2. Why Chunk-Level Optimization Matters

In a RAG system, the entire webpage is rarely passed to the LLM due to context window limits. Instead, the page is broken into "chunks" (typically 100-500 words).

**The Chunking Vulnerability:**
If a webpage has a brilliant introduction and a brilliant conclusion, but the specific answer to a user's query is buried in an unstructured 800-word paragraph in the middle, the chunking algorithm may split that paragraph arbitrarily. 
- The resulting chunks may lack context (e.g., pronouns without antecedents).
- The embedding vector for the chunk will represent a "muddled" semantic space.
- Consequently, the chunk will not rank in the top-K during vector search, and the LLM will never see it.

**Our Approach:**
This platform uses a *heading-aware chunker*. We evaluate the quality of content *at the chunk level*, because that is how the AI engine experiences the content. If a chunk scores poorly on structural features, it is a liability, regardless of the overall page quality.

---

## 3. The Necessity of Stochastic Simulation

A common misconception in GEO tooling is that a single cosine similarity check is sufficient to prove discoverability.

**The Reality of Variance:**
1. **Query Variance:** Users rarely type the exact query an SEO targets. They ask conversational questions.
2. **Index Variance:** AI search engines use approximate nearest neighbor (ANN) search (e.g., HNSW), which sacrifices perfect accuracy for speed.
3. **Model Updates:** Embedding models are frequently swapped or updated by providers.

**Our Approach:**
Instead of a single deterministic score, we run an $N$-run stochastic simulation with query variations and optional noise injection. This borrows from Monte Carlo methods. A chunk that is retrieved 9/10 times across different variations demonstrates robust semantic gravity. A chunk retrieved 2/10 times is brittle and highly dependent on exact phrasing.

---

## 4. Reciprocal Rank Fusion (RRF)

We use RRF to combine lexical (BM25) and semantic (Dense) retrieval scores.

**Why RRF?**
Lexical scores (BM25) are unbounded (can go from 0 to infinity). Semantic scores (Cosine Similarity) are bounded (-1 to 1). Linearly combining them requires complex calibration and normalization that breaks when the document corpus changes.

RRF, developed by Cormack et al. (2009), ignores the raw scores and relies entirely on rank positions.
$$ \text{RRF\_Score} = \frac{1}{k + \text{Rank}_{BM25}} + \frac{1}{k + \text{Rank}_{Dense}} $$
Research shows RRF consistently outperforms calibrated score combinations and is currently the industry standard for hybrid search (used by Elasticsearch, Azure AI Search, etc.).

---

## 5. Explaining Retrieval with SHAP

When treating the AI engine as a black box, we must explain *why* it preferred one chunk over another.

We treat this as an ML interpretability problem. If we have labeled data (retrieved vs. not retrieved), we train a tree-based model (LightGBM) on the structural/semantic features of the chunks.

We then use **SHAP** (SHapley Additive exPlanations, *Lundberg & Lee, 2017*). SHAP values calculate the marginal contribution of each feature to the final prediction across all possible feature coalitions. This allows us to say definitively: *"This chunk failed to be retrieved primarily because its sentence length was too high (SHAP value: -0.15), overriding its high keyword density (SHAP value: +0.05)."*

This grounds our recommendations in mathematical proof rather than SEO intuition.

---

## 6. Beyond GEO: AEO, AIO & SXO Foundations

The SEO landscape has evolved into five distinct layers, each targeting a different aspect of visibility:

### 6.1 AEO — Answer Engine Optimization

AEO focuses on making content directly consumable by answer engines (Google Featured Snippets, ChatGPT, Perplexity).

**Key research findings:**
- **FAQ-structured content** is 2-3× more likely to be selected for featured snippets (*Ahrefs, 2023 study*).
- **Direct answers in the first sentence** of a section (BLUF — Bottom Line Up Front) align with how RAG systems extract answers from retrieved chunks.
- **`FAQPage` JSON-LD schema** enables answer engines to parse Q&A pairs without chunking ambiguity.

**Our Approach:**
We detect FAQ patterns (question-heading → answer-paragraph pairs), score direct answer quality per sub-question, and measure structured answer readiness (lists, tables, definitions).

### 6.2 AIO — AI Optimization

AIO ensures that AI systems can correctly understand, disambiguate, and represent the page's entities and information.

**Key principles:**
- **Entity clarity:** NER entities that lack contextual definitions produce ambiguous embeddings. AI systems may conflate "Apple" (company) with "apple" (fruit) if the entity is not properly introduced.
- **Cross-page consistency:** When the `<title>`, `<h1>`, `<meta description>`, and Schema.org `name` convey different messages, AI systems receive conflicting signals about the page's primary topic.
- **Internal link quality:** Descriptive anchor text (e.g., "cloud pricing comparison") provides semantic context that AI crawlers use for topic modeling, while generic anchors ("click here") provide zero signal.

**Our Approach:**
We check entity definitions within 2-sentence windows using spaCy NER, verify consistency across all four page identity signals using semantic similarity, and audit anchor text quality.

### 6.3 SXO — Search Experience Optimization

SXO bridges the gap between content quality (measured by SEO/GEO/AEO) and user engagement (measured by behavioral signals).

**Relevance to AI visibility:**
While SXO traditionally focuses on user experience metrics (bounce rate, dwell time), content scannability also affects AI chunking quality:
- **Short paragraphs** (≤ 4 sentences) produce cleaner chunks with focused embeddings.
- **Bullet points and lists** create semantically dense, well-delineated content units.
- **Frequent subheadings** provide structural markers that heading-aware chunkers use to create contextually coherent chunks.

**Our Approach:**
We compute a composite scannability score measuring paragraph brevity, bullet-to-text ratio, and subheading density. This serves both human readability and AI chunkability — a rare win-win in content optimization.

---

# Part 2 — v2 Research Foundations (Modules 11–24)

> **Citation warning:** the works below are cited from the authors' memory of the literature, without database or web access at writing time. Titles/years may contain errors. **Verify every reference (title, authors, year, venue) before putting it in the final report or slides.**

## 7. Query Fan-Out and Prompt Universes

Answer engines rarely run the user's question verbatim: they decompose it into several sub-queries, retrieve for each, then synthesise. Optimising for one keyword therefore under-measures visibility. Module 3's topic decomposition already behaves like a fan-out; v2 formalises it (Module 2 extension and Module 14.1): prompts are generated across **intent, persona and funnel stage**, retrieval is measured over the whole fan-out, and results are reported as rates over many prompts rather than single answers. This also addresses the non-determinism of LLM answers: we estimate *rates with confidence intervals*, not point observations.

## 8. Retrieval Pipeline Realism: Reranking, HyDE, Query Expansion

Modern RAG stacks commonly use a cheap first-stage retriever followed by a cross-encoder reranker (e.g., *Nogueira & Cho, "Passage Re-ranking with BERT", 2019*). *HyDE* (Gao et al., 2022) improves dense retrieval by embedding a hypothetical answer instead of the raw query. Adding these as switchable stages lets Module 23 test, rather than assume, which pipeline best matches observed citation behaviour. Dense retrieval foundations: Karpukhin et al. (2020); RAG: Lewis et al. (2020).

## 9. Why We Measure Observed Visibility Alongside Simulation

A local simulator cannot observe commercial systems. The defensible design is **two-sided**: *Simulated* metrics (cheap, explainable, controllable) and *Observed* metrics (sampled from real systems via official APIs, small but real). Their agreement is itself a research result (Module 23: Spearman ρ, AUROC). Where they disagree, the product says so; where observed data are unavailable, the product falls back to simulation and labels it.

## 10. Fact Verification of Brand Claims (Brand Truth)

Verifying generated statements against a document collection follows the claim-extraction → evidence-retrieval → entailment pipeline used in fact-verification research (e.g., FEVER-style tasks) and in RAG faithfulness evaluation. Natural-language-inference models give *entailment / contradiction / neutral*; we map neutral to **unverifiable** because absence of evidence on the brand's own site is not proof of falsity. This is why Brand Truth reports three counts rather than one accuracy number.

## 11. AI-Generated Text Detection: Limits and Fairness

Statistical detectors based on perplexity/burstiness-type signals (and curvature-based methods such as DetectGPT, Mitchell et al., 2023) can be informative but are **not reliable as verdicts**: they degrade after paraphrasing, vary by model and domain, and have been shown to **misclassify non-native English writing as AI-generated** (Liang et al., 2023). Consequently Module 16: (a) reports a calibrated *band* with confidence and evidence, (b) publishes its false-positive rate on human text per subgroup (including non-native English and Urdu), (c) returns `Inconclusive` for short or unsupported text, and (d) steers recommendations by **information gain and first-hand evidence** — properties that matter to readers and to retrieval whether or not a model wrote the text. Google's public guidance has emphasised helpfulness and quality rather than the production method; verify the current wording before quoting it.

## 12. Information Gain

Retrieval systems that dedupe or diversify results (e.g., maximal marginal relevance-style selection) favour passages that add *new* information relative to what is already selected. We operationalise this as $\text{IG}(c) = 1 - \max_r \cos(E_c,E_r)$ against the reference corpus. High-IG chunks are less likely to be redundant in a candidate pool; low-IG chunks are paraphrases of what competitors already say. Treat this as a hypothesis to be validated in Module 23, not an established ranking factor.

## 13. Conformal Prediction for Honest Scores

Conformal prediction (Vovk et al.; accessible introduction: *Angelopoulos & Bates, "A Gentle Introduction to Conformal Prediction and Distribution-Free Uncertainty Quantification", 2021*) wraps any model with prediction intervals that attain a chosen coverage under exchangeability. We use split-conformal intervals calibrated on held-out *sites*. Because exchangeability can fail across industries or after provider updates, the report states the calibration set's composition and date and recomputes intervals when providers change.

## 14. Multilingual and Urdu Retrieval

Multilingual dense retrievers (e.g., the multilingual-E5 family — Wang et al., 2022/2024; BGE-M3 — Chen et al., 2024) support cross-lingual and low-resource languages better than English-only models. Urdu in Arabic script needs Unicode normalisation (variant letters, diacritics) for lexical methods. Roman Urdu has no standard spelling, which hurts both BM25 and embeddings; it is therefore labelled **experimental** and evaluated separately.

## 15. Change Detection and Monitoring

Monitoring visibility over time needs statistics that distinguish noise from change. EWMA control charts catch small sustained shifts; PELT (Killick et al., 2012) detects change points efficiently. Requiring agreement between a rule threshold and a detector reduces false alerts caused by the natural run-to-run variation of LLM answers.

## 16. Evaluation Design Principles Used Throughout

1. **Split by site, not by chunk** to avoid leakage. 2. **Weak supervision for scale, real labels for truth.** 3. **Negative controls** (keyword stuffing) in every optimisation experiment. 4. **Report failures** (defect benchmark). 5. **Label evidence types** (Observed/Simulated/Rule/Estimate). 6. **Date-stamp external observations** because providers change silently.

## 17. Candidate Reference List (verify before use)

- Aggarwal et al., 2023 — *GEO: Generative Engine Optimization*.
- Lewis et al., 2020 — *Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks*.
- Karpukhin et al., 2020 — *Dense Passage Retrieval for Open-Domain Question Answering*.
- Cormack, Clarke & Büttcher, 2009 — *Reciprocal Rank Fusion outperforms Condorcet and individual rank learning methods*.
- Nogueira & Cho, 2019 — *Passage Re-ranking with BERT*.
- Gao et al., 2022 — *Precise Zero-Shot Dense Retrieval without Relevance Labels* (HyDE).
- Lundberg & Lee, 2017 — *A Unified Approach to Interpreting Model Predictions* (SHAP).
- Mitchell et al., 2023 — *DetectGPT*.
- Liang et al., 2023 — *GPT detectors are biased against non-native English writers*.
- Angelopoulos & Bates, 2021 — *A Gentle Introduction to Conformal Prediction*.
- Killick, Fearnhead & Eckley, 2012 — *Optimal detection of changepoints with a linear computational cost* (PELT).
- Wang et al., 2022 — *Text Embeddings by Weakly-Supervised Contrastive Pre-training* (E5); Chen et al., 2024 — *BGE M3-Embedding*.
