# Methodology — How the System Computes Metrics (v2.1)

This document explains exactly how the AI Augmented Precision Auditing platform calculates scores, detects gaps, and evaluates content. **There are no fabricated metrics in this system; every number is derived from a defined algorithmic process.**

---

## 1. Module 1: Retrieval Audit (Generative Discoverability)

The goal of Module 1 is to answer: *If a user asks an AI engine a question about this topic, how likely is the target page to be cited as a source?*

### 1.1 Query Variation Generation

AI engines receive queries in many different forms. A single query test is insufficient.

- **With LLM:** The system prompts the LLM to generate $N$ variations of the base topic (e.g., informational, comparative, transactional).
- **Without LLM (Fallback):** The system uses a predefined set of 12 deterministic templates (e.g., "What is [Topic]?", "How does [Topic] work?", "Benefits of [Topic]").

### 1.2 Stochastic Retrieval Simulation

Real AI engines have variance (due to index updates, query routing, or A/B testing). To simulate this, we perform an $N$-run simulation (default $N=10$).

In each run $i$:
1. Select a query variation $Q_i$.
2. Inject small Gaussian noise ($\mu=0, \sigma=0.01$) to the query embedding to simulate semantic drift.
3. Sample a subset (85%) of the total chunk pool to simulate index partitions.
4. Retrieve the top-$K$ chunks using the selected retrieval method (Hybrid by default).

### 1.3 Retrieval Methods

#### A. BM25 (Lexical)
Uses the standard BM25 ranking function. Good for exact keyword matches.

#### B. Dense (Semantic)
Uses `BAAI/bge-small-en-v1.5` embeddings.
Score is the cosine similarity between the query embedding $E_q$ and the chunk embedding $E_c$. Since vectors are L2-normalized, we compute the dot product:
$$ \text{Similarity}(Q, C) = E_q \cdot E_c $$

#### C. Hybrid with Reciprocal Rank Fusion (RRF)
Combines lexical and semantic signals without needing normalized score distributions.
$$ \text{RRF\_Score}(C) = \frac{1}{k + \text{Rank}_{BM25}(C)} + \frac{1}{k + \text{Rank}_{Dense}(C)} $$
Where $k$ is a constant (default 60).

#### D. Joint Embedding Vector Retrieval (JEV — optional, v2.1)

When a joint embedding model is enabled (e.g., `BAAI/bge-m3`), the system upgrades from isolated dense/sparse signals to a **unified multi-representation vector space**. BGE-M3 produces dense vectors, learned sparse lexical weights, and multi-vector ColBERT token embeddings in a single forward pass.

**Pillar 1 — Hierarchical Contextual Fusion.** Standard RAG embeds `chunk.text` raw. JEV conditions each chunk's vector on its structural ancestry and anchor questions:
$$ v_{JEV}(C_i) = \text{L2Norm}\bigl(\alpha \cdot e(\text{Title} \oplus \text{HeadingPath}_i) + \beta \cdot e(\text{ChunkText}_i) + \gamma \cdot e(Q_{\text{anchor}}(C_i))\bigr) $$
Default weights: $\alpha = 0.20$, $\beta = 0.65$, $\gamma = 0.15$ (configurable). When no anchor questions are available, $\gamma$ is redistributed proportionally to $\alpha$ and $\beta$.

**Pillar 2 — Tri-Modal Joint Scoring.** Every query–chunk pair is evaluated across three views simultaneously:
- *Dense semantic:* $S_{\text{dense}}(Q, C) = \langle v_{JEV}(Q),\; v_{JEV}(C) \rangle$
- *Learned sparse lexical:* $S_{\text{sparse}}(Q, C) = \sum_{t \in Q \cap C} w_t^{(Q)} \cdot w_t^{(C)}$
- *Multi-vector late interaction (ColBERT MaxSim):* $S_{\text{colbert}}(Q, C) = \frac{1}{|Q|} \sum_{i=1}^{|Q|} \max_{j=1\ldots|C|} (q_i \cdot c_j^\top)$

Unified JEV score:
$$ S_{JEV}(Q, C) = 0.40 \cdot S_{\text{dense}} + 0.20 \cdot S_{\text{sparse}} + 0.40 \cdot S_{\text{colbert}} $$
These weights are starting heuristics validated in Module 23 (§6 ablation grid).

**Pillar 3 — Cross-Modal Visual-Text JEV.** Images processed in Module 18.3 (OCR + CLIP) are converted into `VisualChunk` entries whose JEV vectors fuse the CLIP image-text projection, OCR extracted text, and alt text. This allows Module 4 (RAG Evidence) to retrieve a competitor's infographic or pricing chart as gap evidence.

**Pillar 4 — Sub-Span Evidence Highlighting.** Because MaxSim computes token-by-token alignment, the system identifies the *exact sentence* inside a 300-word chunk that best matches the query. This powers the teal-highlighted evidence spans on Page 6 (RAG Evidence Cards).

**Context Drift (Feature 28):** $\text{ContextDrift}(C_i) = \cos(e_{\text{raw\_chunk}},\; v_{JEV\_with\_heading}})$ — measures whether a chunk's heading matches or contradicts its body. Poor headings (e.g., "Overview" instead of "Enterprise Cloud Pricing") pull the joint vector away from relevant queries, naturally penalizing bad heading hierarchy.

**Graceful Degradation:** If BGE-M3 is not available or RAM is insufficient, the system falls back to standard Hybrid RRF (§1.3C) with `bge-small-en-v1.5`. JEV is only promoted to default if it outperforms the two-signal baseline on the ground-truth citation set (Module 23 §6). Under ONNX INT8 quantization and 2-stage retrieval (ColBERT MaxSim on Top-20 candidates only), a 3-page audit stays within the < 45-second target.

### 1.4 Frequency Scoring

After $N$ runs, we calculate three core metrics for each chunk:

1. **Retrieval Frequency:** The percentage of runs where the chunk appeared in the top-$K$.
   $$ \text{Frequency} = \frac{\text{Times Retrieved}}{N} $$
2. **Average Rank:** The mean rank of the chunk, calculated *only* across the runs where it was retrieved.
3. **Consistency:** The standard deviation of the ranks. Lower is better.

### 1.5 GEO Retrieval Score (page-level, 0–100) — v2.1

The page-level score shown on Page 4 ("GEO Score") and explained on Page 8 is a **rank-weighted** average of chunk frequencies, so chunks that are retrieved *and* ranked high count more:

$$ \text{GEO\_Score} = 100 \times \frac{\sum_{c \in T} \text{Frequency}(c) \cdot \frac{1}{\text{Rank}(c)}}{\sum_{c \in T} \frac{1}{\text{Rank}(c)}} $$

- $T$ = all chunks of the target page; $\text{Rank}(c)$ = Average Rank from §1.4.
- **Never-retrieved chunks** ($\text{Frequency}=0$) get the penalty rank $\text{Rank}(c) = K+1$, so they still enter the denominator. Without this rule a page with one perfect chunk and many invisible chunks would score 100.
- The plain **Retrieval Frequency (%)** card on Page 4 is the unweighted mean of $\text{Frequency}(c)$ over $T$, shown next to the GEO Score for transparency.
- Bands: 80–100 Excellent · 65–79 Good · 50–64 Fair · 0–49 Poor.

---

## 2. Module 2: Content Coverage (Semantic Gaps)

The goal of Module 2 is to answer: *What information is missing from the target page that competitors (or reference pages) cover?*

### 2.1 Topic Decomposition

The main topic is broken down into 10–25 specific sub-questions.
- **With LLM:** Prompted to act as a domain expert generating an exhaustive syllabus.
- **Without LLM (Fallback):** Uses deterministic templates combined with noun-phrase extraction.

### 2.2 Coverage Scoring

For every sub-question $Q$ and every page $P$:
1. Retrieve the top-3 chunks from page $P$ most similar to $Q$ using dense embeddings (or joint dense-sparse similarity when JEV mode is enabled — see §1.3D).
2. The coverage score is the maximum similarity score among those top-3 chunks.
   $$ \text{Coverage}(Q, P) = \max_{c \in \text{Top3}(P)} \text{Similarity}(Q, c) $$

### 2.3 Coverage Thresholds

Coverage scores are mapped to discrete levels (configurable):
- **≥ 0.80:** Strongly Covered
- **≥ 0.65:** Partially Covered
- **≥ 0.50:** Weakly Covered
- **< 0.50:** Not Covered

### 2.4 Gap Detection Types

We compare the Target Page ($T$) against Reference Pages ($R_1, R_2, \dots$).

- **Type A (Missing):** Target $< 0.50$, AND at least one Reference $\ge 0.65$. (You don't have it, a competitor clearly does).
- **Type B (Weak):** Target is $0.50 - 0.65$, AND at least one Reference $\ge 0.80$. (You mention it briefly, a competitor covers it deeply).
- **Type C (Unstructured):** Target has good overall coverage across many chunks, but no single chunk scores high enough. (The information is there, but scattered and hard for an AI to retrieve as a single cohesive answer). Exact rule (v2.1):
  $$ \max_{c \in P} \text{Sim}(Q, c) < 0.65 \quad \text{AND} \quad \operatorname{mean}_{c \in \text{Top3}(P)} \text{Sim}(Q, c) \ge 0.52 $$
  *Precedence:* this range overlaps the Type B target range. If the Type B competitor condition (a Reference $\ge 0.80$) also holds, the gap is labelled **Type B**; otherwise **Type C**. Each gap carries exactly one label.
- **Type D (Competitive):** Target trails the best Reference by $\ge 0.20$ coverage points (i.e., $\text{Coverage}_{\text{best ref}} - \text{Coverage}_{\text{target}} \ge 0.20$). Applies only when the target already has partial coverage ($\ge 0.50$) but a competitor is significantly stronger.
- **Gold Opportunity:** Target $< 0.50$ AND ALL References $< 0.50$. (Nobody covers this. Adding it makes you the sole authoritative source).

---

## 3. Machine Learning Scoring & Recommendations

We evaluate the quality of individual chunks to explain *why* they were or were not retrieved.

### 3.1 Feature Extraction

For every chunk, we extract features across five categories:
1. **Structural:** Word count, sentence length, presence of lists/tables.
2. **Semantic:** Heading depth, heading relevance to topic, readability score.
3. **Contextual:** Position ratio in the document (header vs. footer).
4. **AEO (Answer Engine):** FAQ pattern presence, direct answer score, structured answer density.
5. **AIO/SXO (AI & Search Experience):** Entity clarity, scannability score.

### 3.2 Baseline Scoring (No Model)

If no trained model exists, we use a deterministic weighted sum of heuristics:
$$ \text{Score}_{Base} = (0.4 \times \text{Similarity}) + (0.3 \times \text{HeadingRelevance}) + (0.2 \times \text{StructureScore}) + (0.1 \times \text{PositionScore}) $$
*Note: This is explicitly labeled in the UI as a Baseline Score.*

**Bounds (v2.1)** — every term is in $[0,1]$, so $\text{Score}_{Base} \in [0,1]$:
- $\text{Similarity}$ and $\text{HeadingRelevance}$ are cosine similarities clipped with $\max(0,\cdot)$.
- $\text{StructureScore} = 0.5 \cdot \text{Scannability} + 0.5 \cdot \text{StructuredReadiness} \in [0,1]$, both computed **on the chunk** (§5.6; chunk-level StructuredReadiness = 1 if the chunk contains a list, table or definition pattern, else 0).
- $\text{PositionScore} = 1 - 0.5 \cdot \text{position\_ratio} \in [0.5, 1.0]$ (earlier in the page = higher).

### 3.3 ML Scoring (With Trained Model)

If labeled data exists, we use a LightGBM classifier.
$$ P(\text{Retrieved} | \text{Features}) $$
We use SHAP (SHapley Additive exPlanations) to determine which features contributed most to the prediction.

### 3.4 Fix Generation

For poorly performing chunks, we identify the lowest-scoring features (or most negative SHAP values) and map them to structural fixes.
- *E.g., If `has_list` is False and `sentence_length` is very high:* "Convert this long paragraph into a bulleted list to improve AI parsing."

---

## 4. Unified Scoring

The final output is a Unified Score that combines Discoverability (M1) and Coverage (M2).

$$ \text{Unified\_Score} = (W_{retrieval} \times \text{GEO\_Score}) + (W_{coverage} \times \text{Avg\_Target\_Coverage}) $$

Where $W_{retrieval}$ and $W_{coverage}$ are user-configurable weights (default 50/50).

### 4.1 Priority Action Plan

Recommendations are ranked using a Priority Score:
$$ \text{Priority} = S_{gap} \times I_{question} \times (0.5 + 0.5 \cdot E_{strength}) \times \frac{1}{C_{effort}} $$
- $S_{gap}$: Severity of the gap (e.g., Missing = 1.0, Weak = 0.5).
- $I_{question}$: Importance of the sub-question.
- $E_{strength} \in [0,1]$: Strength of the supporting RAG evidence found.
- **Why the $(0.5 + 0.5 \cdot E_{strength})$ boost (v2.1):** the original pure product made Priority = 0 whenever no competitor evidence exists — exactly the case for **Gold Opportunities** and many technical fixes. The bounded boost keeps evidence as a multiplier in $[0.5, 1.0]$ without zeroing these items.
- $C_{effort}$: Estimated effort to implement the fix (1-5 scale).

---

## 5. AEO, AIO & SXO Layer Metrics

These metrics extend the platform beyond traditional SEO and GEO to cover all five layers of modern search visibility.

### 5.1 AEO: Direct Answer Scoring

For each sub-question $Q$ and matching target section $S$:
1. Identify the section whose heading has highest semantic similarity to $Q$.
2. Extract the first 2 sentences of that section.
3. Compute cosine similarity between those sentences and $Q$.
$$ \text{DirectAnswer}(Q) = \text{Similarity}(Q, \text{First2Sentences}(S)) $$
- **≥ 0.75:** Strong direct answer (answer-engine ready)
- **≥ 0.55:** Partial answer (needs sharpening)
- **< 0.55:** No direct answer (buried or missing)

### 5.2 AEO: Structured Answer Readiness

Measures how well content is formatted for answer-engine extraction:
$$ \text{StructuredReadiness} = \frac{\text{Chunks with lists/tables/definitions}}{\text{Total chunks}} $$
Higher ratios indicate content that AI answer engines can more easily parse into structured responses.

### 5.3 AEO: FAQ Content Pattern Detection

Scans the page's HTML heading structure for Q&A patterns:
1. Identify headings that contain question words ("What", "How", "Why", "When", "Is", "Can", "?").
2. Check if the immediately following paragraph provides a concise answer (≤ 100 words).
3. Score = ratio of Q&A pairs to total heading sections.

### 5.4 AIO: Entity Clarity Score

For each Named Entity (NER) detected in the content via spaCy:
1. Find the first mention of the entity.
2. Check if a defining clause, appositive, or contextual description appears within 2 sentences.
3. Entity Clarity = ratio of well-defined entities to total unique entities.
$$ \text{EntityClarity} = \frac{|\text{Entities with definition within 2 sentences}|}{|\text{Total unique entities}|} $$

### 5.5 AIO: Cross-page Information Consistency

Checks alignment between four key page elements:
- `<title>` tag
- `<h1>` text
- `<meta description>` content
- Schema.org `name` / `headline` property

Consistency is measured via pairwise semantic similarity. A warning is raised if any pair has similarity < 0.70 or if there is a factual contradiction (e.g., different product names).

### 5.6 SXO: Content Scannability Score

Composite metric measuring how easily a user (or AI) can scan the content:
$$ \text{Scannability} = 0.4 \times \text{ParagraphBrevity} + 0.3 \times \text{BulletRatio} + 0.3 \times \text{SubheadingDensity} $$
- **ParagraphBrevity:** Proportion of paragraphs ≤ 4 sentences (0.0–1.0)
- **BulletRatio:** Ratio of bulleted/numbered list items to total sentences (0.0–1.0)
- **SubheadingDensity:** Number of H2/H3 headings per 500 words (normalized 0.0–1.0)

---

# Part 2 — v2 Methodology (Modules 11–24)

> **Numbering note:** section numbers in this file are local. Canonical module numbers are in `project_scope_and_dataset.md` (§1.3, Modules 0–10) and `v2_modules_spec.md` (Modules 11–24).
> **Honesty rule:** every formula below that contains weights is a **starting heuristic**. Weights are configurable and are re-tuned/validated in Module 23 (`validation_and_evaluation_plan.md`). The UI labels such scores accordingly.

## 6. Module 11: Competitor Discovery Score

For each candidate domain/page *d* (after crawling and embedding):

$$ \text{CompScore}(d) = w_1\,\text{SemSim}(T,d) + w_2\,\text{SERPFreq}(d) + w_3\,\text{AIMention}(d) + w_4\,\text{EntityOverlap}(T,d) - \text{TypePenalty}(d) $$

Default weights: $w_1=0.40,\ w_2=0.25,\ w_3=0.20,\ w_4=0.15$.

- **SemSim(T,d):** average of the top-$k$ ($k=5$) best chunk-to-chunk cosine similarities between target $T$ and candidate $d$ (a "best-match" similarity, more robust than comparing two centroids; centroid cosine is also reported for transparency).
- **SERPFreq(d):** fraction of discovery queries whose search results contained *d* (0 when no search API is configured; weights are renormalised).
- **AIMention(d):** fraction of discovery-prompt LLM answers that mention or cite *d* (0 when no LLM key; renormalised).
- **EntityOverlap(T,d):** Jaccard overlap of named-entity sets (spaCy).
- **TypePenalty(d):** subtracts a fixed amount for `serp_aggregator` and `authority_reference` classes so Wikipedia/Reddit do not outrank real competitors; those remain visible under their own tab.
- **Sub-question overlap:** share of the target's sub-questions (M3) for which the candidate scores ≥ 0.65 coverage; shown next to the score.

**Classes (rule-based, then LLM-assisted for ambiguity):** `direct_competitor` (commercial pages offering the same product/service), `content_competitor` (informational pages for the same topic), `serp_aggregator`, `authority_reference`, `unrelated`.

**Confirmation of a user-supplied competitor:** `confirmed` if CompScore ≥ 0.55 *and* sub-question overlap ≥ 30%; `weak` if CompScore ≥ 0.40; otherwise `not a content competitor`. Thresholds are heuristic and calibrated on the 10 seed sites (M23).

## 7. Module 12: Site Health Score

Each check $i$ returns a status score $s_i \in \{1.0 \text{ pass},\ 0.5 \text{ warn},\ 0 \text{ fail}\}$ (or a continuous value for rates, e.g., share of pages with a unique title). Checks are grouped into categories $g$ with weights $W_g$:

$$ \text{SiteHealth} = 100 \times \sum_g W_g \cdot \frac{\sum_{i\in g} v_i\, s_i}{\sum_{i\in g} v_i} $$

where $v_i$ is a per-check severity weight (e.g., `Disallow: /` = 5, missing alt on one image = 1). Default category weights: Indexability 0.20, Status & Redirects 0.20, Canonicals & Duplicates 0.15, Structure & Links 0.15, HTTPS 0.10, Schema 0.10, Headings/Slugs/Images 0.10.

**Definitions**
- **Click depth:** shortest path length from the homepage in the crawled link graph (BFS). Important pages with depth > 3 → warn.
- **Orphan page:** URL present in the sitemap (or known by other means) with zero internal in-links from crawled pages.
- **Redirect chain length:** number of hops until a final non-3xx response; > 1 hop → warn; loop → fail.
- **Soft-404 heuristic:** HTTP 200 and (body text < 200 chars after boilerplate removal, or contains a "not found" template phrase, or title similar to known 404 titles).
- **Length guidance:** titles ≈ 50–60 characters and meta descriptions ≈ 150–160 are *heuristics* (real truncation depends on pixel width) and are shown as warnings, not failures.
- **Thresholds for Core Web Vitals** (from PSI field data when available): LCP ≤ 2.5 s, INP ≤ 200 ms, CLS ≤ 0.1.

## 8. Module 13: Raw vs Rendered Parity

For each page, let $R$ = main-content tokens from raw HTML and $D$ = main-content tokens from the rendered DOM (same extractor). Tokens are treated as **multisets** (bag-of-words counts), not unique sets (v2.1) — a unique-set intersection would report ~100% parity for a page whose raw HTML contains each word once but whose rendered DOM repeats them in many JS-loaded paragraphs:

$$ \text{ContentParity} = \frac{\sum_{t} \min\big(\text{count}_R(t),\ \text{count}_D(t)\big)}{\sum_{t} \text{count}_D(t)} \in [0,1] $$

Similarly **LinkParity** (share of rendered `<a href>` links also present in raw HTML) and **MetaParity** (title, meta description, canonical, JSON-LD present and equal). Verdict: `AI-visible` if ContentParity ≥ 0.90 and MetaParity = 1; `partially AI-visible` if 0.50 ≤ ContentParity < 0.90; `invisible without JS` if < 0.50 or the raw main-content is nearly empty. Thresholds are heuristic and validated on fixtures (static, SSR, SPA).

## 9. Module 14: AI Visibility Metrics

Let a run set contain $N$ answers across prompts $p$ and repeats. For brand $b$:

- **Share of Model:** $\text{SoM}(b) = \dfrac{\#\{\text{answers mentioning } b\}}{N}$
- **Citation Share:** $\text{CS}(b) = \dfrac{\#\{\text{answers citing a URL on } b\text{'s domain}\}}{N}$ (only for providers that return citations).
- **Position-weighted Visibility:** $\text{PWV}(b) = \dfrac{1}{N}\sum_{a} \dfrac{1}{\text{rank}_a(b)}$, with $\text{rank}_a(b)$ the order of first mention in answer $a$ (0 contribution if absent).
- **Citation Gap:** prompts where at least one competitor is cited in ≥ 50% of runs and $b$ is cited in 0%.
- **Confidence:** Wilson score interval for each proportion; with few runs the interval is wide and the UI says so. Non-determinism is handled by repeating each prompt $n$ times and reporting rates, never single answers.
- **Sentiment:** local classifier (positive/neutral/negative); shown as counts, not as a single "sentiment score".

**Prompt Universe sizing:** target ≥ 50 prompts per topic; the stability of SoM is checked by split-half reliability (correlation of SoM between two random halves of the prompts).

**Mini-Answer Synthesizer:** retrieval (M2 pipeline) → top-$k$ chunks → generation constrained to the retrieved chunks with citation indices; a post-check rejects sentences not supported by any retrieved chunk (reuses M4 faithfulness). Output is always labelled *Simulated*.

## 10. Module 15: Brand Truth

For $C$ extracted atomic claims about the brand, each verified against retrieved evidence:

$$ \text{HallucinationRate} = \frac{|\text{contradicted}|}{C},\qquad \text{BrandTruthScore} = 100 \times \frac{|\text{supported}| }{|\text{supported}|+|\text{contradicted}|+\lambda\,|\text{unverifiable}|} $$

with $\lambda = 0.5$ by default (unverifiable claims are not treated as false, but they do not count as true). The UI always shows the three counts next to the score. NLI decisions below a confidence threshold are routed to `unverifiable`.

## 11. Module 16: AI-Likeness, Information Gain, Generic Content Score

**Signals** S1–S7 (see `v2_modules_spec.md`) are normalised to $[0,1]$ per language. A logistic model combines them:

$$ P(\text{AI-like}\mid x) = \sigma\!\left(\beta_0 + \sum_k \beta_k\, S_k(x)\right) $$

trained on the team's labelled human/LLM corpus and then calibrated (isotonic). **Band:** Low (< 0.30), Medium (0.30–0.60), High (> 0.60), plus `Inconclusive` for very short text or unsupported language. The band is shown with the calibrated confidence and the sentences contributing most to S1/S2/S4. The documented false-positive rate on human text — including non-native English and Urdu — is displayed next to the band.

**Information Gain** of chunk $c$ versus the reference corpus $\mathcal{R}$:

$$ \text{IG}(c) = 1 - \max_{r\in\mathcal{R}} \cos\big(E_c, E_r\big) $$

(optionally blended with the share of entities/numbers in $c$ that appear nowhere in $\mathcal{R}$). Page IG = mean over chunks, plus the count of *unique facts* (numbers with units/dates, named entities absent from references).

**Generic Content Score:**

$$ \text{Generic} = 100\times\big[\,0.5\,(1-\overline{\text{IG}}) + 0.3\,\text{StockPhraseDensity} + 0.2\,\text{NoFirstHandEvidence}\,\big] $$

Lower is better. It — not the AI-likeness band — drives the recommendations.

## 12. Module 17: Tactic Lab and Impact Attribution

**Measured lift** of tactic $t$ on chunk $c$ with query variation set $Q$ and $N$ simulation runs:

$$ \Delta_t = f_{\text{after}}(c) - f_{\text{before}}(c),\qquad f = \frac{\text{times in top-}K}{N} $$

A **bootstrap** over (query, run) pairs gives a 95% interval for $\Delta_t$. A tactic is reported as helpful only if the interval excludes 0. The keyword-stuffing **negative control** must not show a significant lift; if it does, the experiment is flagged as unreliable.

**Anti-fabrication check:** a rewrite is rejected if it introduces any number, date, quotation or source that is absent from both the original text and the retrieved evidence; the user sees placeholders instead.

**Impact attribution:** old and new chunks are aligned by maximum cosine similarity (Hungarian matching with a similarity floor); unmatched new chunks are "added", unmatched old chunks are "removed". Per-chunk $\Delta$score is summed by edit type to attribute the overall change.

## 13. Modules 18–24: Rules, Scores and Statistics

- **Mobile checks (M18):** emulate 390×844; `overflow = document.documentElement.scrollWidth > window.innerWidth`; body font-size from computed style (< 16 px → warn); tap targets measured from bounding boxes (< ≈ 48 px or < 8 px apart → warn); interstitial = fixed/sticky element covering > 30% of the viewport within 3 s of load.
- **Image intelligence (M18):** OCR word count inside an image that does not appear in alt text or nearby text → `text-only-in-image`; alt-vs-image consistency = cosine similarity between a CLIP-style image embedding and the alt-text embedding; low similarity → `possible alt mismatch` (a hint, not a fault).
- **NAP consistency (M19):** normalise phone (E.164) and address tokens; NAP score = share of (field × source) pairs equal to the canonical value, with fuzzy matching (token-set ratio ≥ 90) for names/addresses.
- **Multilingual retrieval (M20):** model chosen by Recall@5 on the Urdu set; reported per language.
- **Drift detection (M21):** EWMA control chart on each metric (λ = 0.3, L = 3σ) plus PELT change-point detection; an alert requires agreement of the rule threshold and either detector, to limit false alarms.
- **Copilot grounding (M22):** answer sentences must be supported by a retrieved passage (faithfulness check); otherwise the answer is replaced by "I don't have evidence for that".
- **GSC quick wins (M24):** candidate if average position ∈ [4, 20], impressions ≥ $I_{min}$ (default: top 25% of the property's queries), and CTR below the property's own position-bucket median; priority = impressions × (expected CTR gain).

## 14. Unified Visibility Score v2

$$ \text{Unified}_{v2} = \sum_m w_m S_m \Big/ \sum_{m \in \text{available}} w_m $$

| Component $S_m$ | Default $w_m$ | Evidence type |
|---|---|---|
| Site Health (M12 + M1 technical) | 0.20 | Rule |
| GEO Retrieval Readiness (M2) | 0.20 | Simulated |
| Content Coverage (M3) | 0.15 | Simulated |
| AI Visibility — Share of Model (M14) | 0.20 | Observed |
| Content Quality & Authenticity (M10/M16: E-E-A-T, information gain) | 0.15 | Rule/Model |
| Brand Truth (M15) | 0.10 | Observed/Model |

**Graceful degradation:** components that cannot run (e.g., no LLM keys → no Observed visibility) are excluded and the remaining weights are renormalised; the report states which components were included. Weights are user-configurable and the default set is reviewed after M23 validation. The three v1 core scores (Technical SEO Health, GEO Retrieval Readiness, Content Coverage) remain visible unchanged.
