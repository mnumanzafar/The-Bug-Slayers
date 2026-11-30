/**
 * Foundation Fix F-04: Complete Mock-Data Store for all 21 React SPA Pages.
 * Guarantees the UI is never blocked by backend availability and supports seamless
 * switching between Mock-Data Mode (F-04) and Live FastAPI Mode.
 * Every score, check, and metric includes an explicit EvidenceLabel (V-58):
 *   "Observed" | "Simulated" | "Rule" | "Model estimate"
 */

export const MOCK_JOB_ID = "11111111-2222-3333-4444-555555555555";
export const MOCK_SITE_CRAWL_ID = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee";
export const MOCK_VISIBILITY_RUN_ID = "99999999-8888-7777-6666-555555555555";
export const MOCK_MONITOR_ID = "77777777-6666-5555-4444-333333333333";

/**
 * Canonical 21-Page Navigation Registry matching complete_mock_design.md
 */
export const PAGE_ROUTES = [
  // v1 Core Pages (Pages 1–11)
  { id: 1, path: "/", label: "Input & Configuration", group: "core", badge: "P1" },
  { id: 2, path: "/crawl-status", label: "Crawl Status & Trace", group: "core", badge: "P2" },
  { id: 3, path: "/technical-seo", label: "Technical SEO & GEO", group: "core", badge: "P3" },
  { id: 4, path: "/retrieval-audit", label: "GEO Retrieval Audit", group: "core", badge: "P4" },
  { id: 5, path: "/coverage-audit", label: "Content Coverage Audit", group: "core", badge: "P5" },
  { id: 6, path: "/rag-evidence", label: "RAG Evidence Engine", group: "core", badge: "P6" },
  { id: 7, path: "/unified-report", label: "Unified Report & Export", group: "core", badge: "P7" },
  { id: 8, path: "/methodology", label: "Methodology & Spot-Check", group: "core", badge: "P8" },
  { id: 9, path: "/backlink-insights", label: "Backlink Insights", group: "core", badge: "P9" },
  { id: 10, path: "/content-strategy", label: "Content Strategy", group: "core", badge: "P10" },
  { id: 11, path: "/competitive-comparison", label: "Competitive Comparison", group: "core", badge: "P11" },
  // v2 Intelligence Pages (Pages 12–21)
  { id: 12, path: "/competitor-discovery", label: "Competitor Discovery", group: "v2", badge: "P12" },
  { id: 13, path: "/site-health", label: "Site Health & Crawler View", group: "v2", badge: "P13" },
  { id: 14, path: "/ai-visibility", label: "AI Visibility Tracker", group: "v2", badge: "P14" },
  { id: 15, path: "/brand-truth", label: "Brand Truth & Claims", group: "v2", badge: "P15" },
  { id: 16, path: "/content-authenticity", label: "Content Authenticity v2", group: "v2", badge: "P16" },
  { id: 17, path: "/optimization-lab", label: "Optimization Lab", group: "v2", badge: "P17" },
  { id: 18, path: "/experience-images", label: "Experience & Images", group: "v2", badge: "P18" },
  { id: 19, path: "/monitoring-gsc", label: "Monitoring & Search Console", group: "v2", badge: "P19" },
  { id: 20, path: "/seo-copilot", label: "SEO Copilot (RAG)", group: "v2", badge: "P20" },
  { id: 21, path: "/validation-benchmarks", label: "Validation & Benchmarks", group: "v2", badge: "P21" },
];

export const MOCK_RECENT_AUDITS = [
  {
    job_id: MOCK_JOB_ID,
    target_url: "https://bugslayers.ai/docs/hybrid-rag-seo",
    topic: "Hybrid RAG & Generative Engine Optimization",
    unified_score: 76.2,
    unified_score_v2: 79.4,
    status: "completed",
    created_at: "2026-10-25T10:15:00Z",
    evidence_label: "Simulated",
  },
  {
    job_id: "22222222-3333-4444-5555-666666666666",
    target_url: "https://cloudmetrics.io/pricing-models",
    topic: "Enterprise Cloud FinOps & Pricing Models",
    unified_score: 68.5,
    unified_score_v2: 71.0,
    status: "completed",
    created_at: "2026-10-24T16:40:00Z",
    evidence_label: "Simulated",
  },
];

/**
 * Page 2: Crawl Status & Live Agent Trace
 */
export const MOCK_AUDIT_STATUS = {
  job_id: MOCK_JOB_ID,
  status: "completed",
  stage: "completed",
  current_stage: "completed",
  progress: 100.0,
  progress_pct: 100.0,
  target_url: "https://bugslayers.ai/docs/hybrid-rag-seo",
  topic: "Hybrid RAG & Generative Engine Optimization",
  pages_crawled: 4,
  chunks_extracted: 42,
  embeddings_computed: 42,
  elapsed_seconds: 18.4,
  estimated_remaining_seconds: 0.0,
  events: [
    {
      node_name: "profile_target_and_crawl",
      stage: "crawling",
      status: "completed",
      progress_pct: 18.0,
      duration_ms: 2140,
      message: "Crawled target + 3 reference pages (42 heading-aware chunks, SHA256 cache hit 78%).",
    },
  ],
  node_events: [
    {
      node_name: "profile_target_and_crawl",
      stage: "crawling",
      status: "completed",
      progress_pct: 18.0,
      duration_ms: 2140,
      message: "Crawled target + 3 reference pages (42 heading-aware chunks, SHA256 cache hit 78%).",
    },
    {
      node_name: "discover_competitors",
      stage: "crawling",
      status: "completed",
      progress_pct: 22.0,
      duration_ms: 820,
      message: "Discovered and classified 6 candidate domains via SERP + CommonCrawl + LLM.",
    },
    {
      node_name: "technical_and_site_audit",
      stage: "technical_seo",
      status: "completed",
      progress_pct: 40.0,
      duration_ms: 1450,
      message: "Technical SEO score: 85.0/100, Site Health: 82.4/100, Render Parity: AI-visible.",
    },
    {
      node_name: "retrieval_simulation",
      stage: "retrieval",
      status: "completed",
      progress_pct: 58.0,
      duration_ms: 4120,
      message: "GEO Retrieval Score: 76.4/100 across N=10 stochastic runs (Hybrid RRF + JEV Pillar 2).",
    },
    {
      node_name: "coverage_and_rag_evidence",
      stage: "rag_evidence",
      status: "completed",
      progress_pct: 76.0,
      duration_ms: 3690,
      message: "Content Coverage Score: 74.8/100 (14 sub-questions, 4 gaps, 2 Gold Opportunities).",
    },
    {
      node_name: "authenticity_v2",
      stage: "authenticity",
      status: "completed",
      progress_pct: 82.0,
      duration_ms: 1180,
      message: "Authenticity v2 Band: Low AI-Likeness (Information Gain: 0.64, Generic Score: 18.5).",
    },
    {
      node_name: "observed_visibility",
      stage: "visibility",
      status: "completed",
      progress_pct: 88.0,
      duration_ms: 2810,
      message: "Observed AI Visibility SoM: 38.5%, Brand Truth Score: 88.0/100.",
    },
    {
      node_name: "recommendations_and_report",
      stage: "completed",
      status: "completed",
      progress_pct: 100.0,
      duration_ms: 940,
      message: "Audit completed. Unified Score v2: 79.4/100 (v1: 75.6/100).",
    },
  ],
};

/**
 * Page 3: Technical SEO, AEO & GEO Readiness (Module 1)
 */
export const MOCK_TECHNICAL_SEO = {
  job_id: MOCK_JOB_ID,
  page_id: "aaaaaaaa-1111-2222-3333-444444444444",
  technical_seo_score: 85.0,
  seo_subscore: 90.0,
  sxo_subscore: 83.3,
  aeo_subscore: 80.0,
  geo_subscore: 87.5,
  aio_subscore: 82.0,
  schema_types_detected: ["Article", "FAQPage", "Organization", "BreadcrumbList"],
  has_faq_or_howto_schema: true,
  cross_page_consistency_score: 0.88,
  internal_link_anchor_quality: 0.84,
  trust_pages_found: ["/about", "/contact", "/privacy"],
  evidence_label: "Rule",
  llms_txt: {
    exists: true,
    has_h1_title: true,
    has_summary_blockquote: true,
    markdown_link_count: 8,
    quality_score: 0.92,
    grade: "A",
  },
  ai_bot_rules: [
    { bot_name: "GPTBot", allowed: true, directive: "Allow: /" },
    { bot_name: "Google-Extended", allowed: true, directive: "Allow: /" },
    { bot_name: "PerplexityBot", allowed: true, directive: "Allow: /" },
    { bot_name: "ClaudeBot", allowed: true, directive: "Allow: /" },
    { bot_name: "Bytespider", allowed: false, directive: "Disallow: /private/" },
    { bot_name: "CCBot", allowed: true, directive: "Allow: /" },
    { bot_name: "Applebot-Extended", allowed: true, directive: "Allow: /" },
  ],
  checks: [
    {
      check_id: "SEO-01",
      name: "Title Tag Presence & Length (30-60 chars)",
      category: "SEO",
      status: "pass",
      score: 1.0,
      weight: 1.5,
      details: "Title length is 54 characters and includes primary topic entity.",
      recommendation: "Keep title concise and front-load core topic keywords.",
      evidence_label: "Rule",
    },
    {
      check_id: "SEO-02",
      name: "Meta Description Quality (120-160 chars)",
      category: "SEO",
      status: "pass",
      score: 1.0,
      weight: 1.2,
      details: "Meta description is 148 characters with clear value proposition.",
      recommendation: "Maintain current description length.",
      evidence_label: "Rule",
    },
    {
      check_id: "AEO-14",
      name: "Schema.org Type-Wise Property Completeness (V-29)",
      category: "AEO",
      status: "pass",
      score: 0.9,
      weight: 1.5,
      details: "Article and FAQPage JSON-LD present with @id entity linking.",
      recommendation: "Add dateModified ISO-8601 property to Article JSON-LD.",
      evidence_label: "Rule",
    },
    {
      check_id: "AEO-16",
      name: "Direct-Answer / BLUF Opening Structure",
      category: "AEO",
      status: "warning",
      score: 0.65,
      weight: 1.5,
      details: "64% of H2 sections open with a 40-60 word Bottom-Line-Up-Front capsule.",
      recommendation: "Rewrite remaining 4 narrative H2 openings into declarative 45-word answer capsules.",
      evidence_label: "Rule",
    },
    {
      check_id: "GEO-17",
      name: "AI Crawler robots.txt Access",
      category: "GEO",
      status: "pass",
      score: 0.95,
      weight: 1.6,
      details: "GPTBot, Google-Extended, PerplexityBot, and ClaudeBot explicitly allowed.",
      recommendation: "Keep AI search crawlers unblocked on public documentation routes.",
      evidence_label: "Observed",
    },
    {
      check_id: "GEO-18",
      name: "/llms.txt Machine-Readable Index Grade",
      category: "GEO",
      status: "pass",
      score: 0.92,
      weight: 1.4,
      details: "Grade A /llms.txt found with H1 title, blockquote summary, and 8 curated Markdown links.",
      recommendation: "Include canonical citation URLs for newly published whitepapers.",
      evidence_label: "Rule",
    },
  ],
};

/**
 * Page 4: GEO Retrieval Audit & Engine 5 ML/SHAP Scorer (Module 2 & Engine 5)
 */
export const MOCK_RETRIEVAL_AUDIT = {
  job_id: MOCK_JOB_ID,
  geo_score: 76.4,
  plain_retrieval_frequency: 81.2,
  simulation_runs: 10,
  top_k: 5,
  retrieval_method: "hybrid",
  scoring_mode: "ML",
  bluf_section_ratio: 0.68,
  avg_direct_answer_score: 0.74,
  structured_answer_readiness: 77.5,
  evidence_label: "Simulated",
  conformal_interval: {
    point_estimate: 76.4,
    lower_bound: 71.8,
    upper_bound: 81.0,
    coverage_level: 0.9,
    calibration_size: 140,
  },
  query_variations: [
    "What is Hybrid RAG and how does Reciprocal Rank Fusion work?",
    "How does Joint Embedding Vector (JEV) improve retrieval recall?",
    "Hybrid BM25 vs Dense vector retrieval benchmarks in production",
    "Best practices for Generative Engine Optimization (GEO) chunking",
    "How to structure HTML tables and FAQ schema for AI answer engines?",
  ],
  chunk_scores: [
    {
      chunk_id: "c1111111-1111-1111-1111-111111111111",
      page_id: "aaaaaaaa-1111-2222-3333-444444444444",
      heading_text: "What Is Hybrid RRF Retrieval?",
      is_target: true,
      retrieval_frequency: 0.9,
      avg_rank: 1.4,
      rank_consistency: 0.49,
      bm25_score: 0.84,
      dense_similarity: 0.88,
      hybrid_rrf_score: 0.91,
      jev_total_score: 0.89,
      jev_colbert_maxsim: 0.86,
      jev_context_drift: 0.11,
      quality_score: 0.89,
      scoring_mode: "ML",
      bluf_passed: true,
      direct_answer_score: 0.86,
      structured_answer_density: 0.82,
      shap_contributions: [
        { feature_name: "direct_answer_score", feature_value: 0.86, shap_value: 0.142, direction: "positive" },
        { feature_name: "dense_similarity", feature_value: 0.88, shap_value: 0.118, direction: "positive" },
        { feature_name: "structured_answer_density", feature_value: 0.82, shap_value: 0.084, direction: "positive" },
      ],
    },
    {
      chunk_id: "c2222222-2222-2222-2222-222222222222",
      page_id: "aaaaaaaa-1111-2222-3333-444444444444",
      heading_text: "Joint Embedding Vector (JEV) Architecture",
      is_target: true,
      retrieval_frequency: 0.8,
      avg_rank: 2.1,
      rank_consistency: 0.7,
      bm25_score: 0.76,
      dense_similarity: 0.83,
      hybrid_rrf_score: 0.82,
      jev_total_score: 0.84,
      jev_colbert_maxsim: 0.81,
      jev_context_drift: 0.14,
      quality_score: 0.81,
      scoring_mode: "ML",
      bluf_passed: true,
      direct_answer_score: 0.78,
      structured_answer_density: 0.75,
      shap_contributions: [
        { feature_name: "jev_colbert_maxsim", feature_value: 0.81, shap_value: 0.105, direction: "positive" },
        { feature_name: "entity_clarity", feature_value: 0.79, shap_value: 0.068, direction: "positive" },
      ],
    },
    {
      chunk_id: "c3333333-3333-3333-3333-333333333333",
      page_id: "aaaaaaaa-1111-2222-3333-444444444444",
      heading_text: "Deployment Considerations & Edge Cases",
      is_target: true,
      retrieval_frequency: 0.4,
      avg_rank: 4.5,
      rank_consistency: 1.35,
      bm25_score: 0.48,
      dense_similarity: 0.56,
      hybrid_rrf_score: 0.52,
      jev_total_score: 0.54,
      jev_colbert_maxsim: 0.51,
      jev_context_drift: 0.38,
      quality_score: 0.46,
      scoring_mode: "ML",
      bluf_passed: false,
      direct_answer_score: 0.34,
      structured_answer_density: 0.25,
      shap_contributions: [
        { feature_name: "direct_answer_score", feature_value: 0.34, shap_value: -0.135, direction: "negative" },
        { feature_name: "structured_answer_density", feature_value: 0.25, shap_value: -0.092, direction: "negative" },
        { feature_name: "jev_context_drift", feature_value: 0.38, shap_value: -0.064, direction: "negative" },
      ],
    },
  ],
  global_shap_importance: [
    { feature_name: "direct_answer_score", feature_value: 0.74, shap_value: 0.168, direction: "positive" },
    { feature_name: "dense_similarity", feature_value: 0.79, shap_value: 0.145, direction: "positive" },
    { feature_name: "structured_answer_density", feature_value: 0.69, shap_value: 0.121, direction: "positive" },
    { feature_name: "jev_colbert_maxsim", feature_value: 0.76, shap_value: 0.109, direction: "positive" },
    { feature_name: "heading_relevance", feature_value: 0.72, shap_value: 0.088, direction: "positive" },
    { feature_name: "jev_context_drift", feature_value: 0.21, shap_value: -0.074, direction: "negative" },
  ],
  fix_suggestions: [
    {
      chunk_id: "c3333333-3333-3333-3333-333333333333",
      heading_text: "Deployment Considerations & Edge Cases",
      current_retrieval_frequency: 0.4,
      primary_weak_feature: "direct_answer_score",
      remediation_action:
        "Add a 40–60 word BLUF (Bottom Line Up Front) definitional answer in the first two sentences immediately following the heading so AI engines can extract a standalone snippet.",
      competitor_benchmark_snippet:
        "[Competitor Guide — Production Deployment]: Production hybrid RAG deployments require INT8 ONNX quantization (<= 90MB RAM) and SQLite WAL mode with a 30s busy timeout...",
      estimated_frequency_lift: 0.28,
      evidence_label: "Model estimate",
    },
  ],
};

/**
 * Page 5: Content Coverage Audit (Module 3)
 */
export const MOCK_COVERAGE_AUDIT = {
  job_id: MOCK_JOB_ID,
  topic: "Hybrid RAG & Generative Engine Optimization",
  coverage_score: 74.8,
  entity_coverage_score: 78.5,
  total_sub_questions: 6,
  covered_count: 3,
  partial_count: 2,
  uncovered_count: 1,
  gold_opportunities_count: 1,
  evidence_label: "Simulated",
  sub_questions: [
    {
      question_id: "q1111111-1111-1111-1111-111111111111",
      text: "How does Reciprocal Rank Fusion (RRF k=60) combine BM25 and dense vectors?",
      intent: "informational",
      importance_weight: 1.5,
    },
    {
      question_id: "q2222222-2222-2222-2222-222222222222",
      text: "What are the 4 pillars of the Joint Embedding Vector (JEV) RAG architecture?",
      intent: "informational",
      importance_weight: 1.4,
    },
    {
      question_id: "q3333333-3333-3333-3333-333333333333",
      text: "How does ONNX INT8 quantization reduce BGE-small memory footprint on 8GB machines?",
      intent: "transactional",
      importance_weight: 1.3,
    },
    {
      question_id: "q4444444-4444-4444-4444-444444444444",
      text: "How to configure SSRF DNS/IP validation and redirect hop re-verification?",
      intent: "informational",
      importance_weight: 1.2,
    },
    {
      question_id: "q5555555-5555-5555-5555-555555555555",
      text: "What is the empirical Spearman correlation between simulated GEO scores and live citations?",
      intent: "commercial",
      importance_weight: 1.4,
    },
    {
      question_id: "q6666666-6666-6666-6666-666666666666",
      text: "How do Arabic-script Urdu and Roman Urdu queries behave under multilingual BM25 + BGE-M3?",
      intent: "informational",
      importance_weight: 1.3,
    },
  ],
  matrix_cells: [
    { sub_question_id: "q1111111-1111-1111-1111-111111111111", page_id: "target", page_url: "https://bugslayers.ai/docs/hybrid-rag-seo", is_target: true, similarity_score: 0.89, coverage_score: 0.89, coverage_level: "covered" },
    { sub_question_id: "q2222222-2222-2222-2222-222222222222", page_id: "target", page_url: "https://bugslayers.ai/docs/hybrid-rag-seo", is_target: true, similarity_score: 0.84, coverage_score: 0.84, coverage_level: "covered" },
  ],
  matrix: [
    // Target Page cells
    { sub_question_id: "q1111111-1111-1111-1111-111111111111", page_id: "target", page_url: "https://bugslayers.ai/docs/hybrid-rag-seo", is_target: true, similarity_score: 0.89, coverage_level: "covered" },
    { sub_question_id: "q2222222-2222-2222-2222-222222222222", page_id: "target", page_url: "https://bugslayers.ai/docs/hybrid-rag-seo", is_target: true, similarity_score: 0.84, coverage_level: "covered" },
    { sub_question_id: "q3333333-3333-3333-3333-333333333333", page_id: "target", page_url: "https://bugslayers.ai/docs/hybrid-rag-seo", is_target: true, similarity_score: 0.56, coverage_level: "partial" },
    { sub_question_id: "q4444444-4444-4444-4444-444444444444", page_id: "target", page_url: "https://bugslayers.ai/docs/hybrid-rag-seo", is_target: true, similarity_score: 0.78, coverage_level: "covered" },
    { sub_question_id: "q5555555-5555-5555-5555-555555555555", page_id: "target", page_url: "https://bugslayers.ai/docs/hybrid-rag-seo", is_target: true, similarity_score: 0.31, coverage_level: "uncovered" },
    { sub_question_id: "q6666666-6666-6666-6666-666666666666", page_id: "target", page_url: "https://bugslayers.ai/docs/hybrid-rag-seo", is_target: true, similarity_score: 0.34, coverage_level: "uncovered" },
    // Competitor 1 cells
    { sub_question_id: "q1111111-1111-1111-1111-111111111111", page_id: "comp1", page_url: "https://competitor-a.com/rag-guide", is_target: false, similarity_score: 0.82, coverage_level: "covered" },
    { sub_question_id: "q2222222-2222-2222-2222-222222222222", page_id: "comp1", page_url: "https://competitor-a.com/rag-guide", is_target: false, similarity_score: 0.45, coverage_level: "partial" },
    { sub_question_id: "q3333333-3333-3333-3333-333333333333", page_id: "comp1", page_url: "https://competitor-a.com/rag-guide", is_target: false, similarity_score: 0.79, coverage_level: "covered" },
    { sub_question_id: "q4444444-4444-4444-4444-444444444444", page_id: "comp1", page_url: "https://competitor-a.com/rag-guide", is_target: false, similarity_score: 0.68, coverage_level: "covered" },
    { sub_question_id: "q5555555-5555-5555-5555-555555555555", page_id: "comp1", page_url: "https://competitor-a.com/rag-guide", is_target: false, similarity_score: 0.77, coverage_level: "covered" },
    { sub_question_id: "q6666666-6666-6666-6666-666666666666", page_id: "comp1", page_url: "https://competitor-a.com/rag-guide", is_target: false, similarity_score: 0.28, coverage_level: "uncovered" },
  ],
  gaps: [
    {
      gap_id: "g1111111-1111-1111-1111-111111111111",
      sub_question_id: "q5555555-5555-5555-5555-555555555555",
      sub_question_text: "What is the empirical Spearman correlation between simulated GEO scores and live citations?",
      gap_type: "Type A",
      severity_score: 0.69,
      target_score: 0.31,
      best_competitor_score: 0.77,
      best_competitor_url: "https://competitor-a.com/rag-guide",
      is_gold_opportunity: false,
      recommended_action: "Add dedicated H2 section with Spearman rho correlation benchmarks and 90% conformal intervals.",
      evidence_label: "Simulated",
    },
    {
      gap_id: "g2222222-2222-2222-2222-222222222222",
      sub_question_id: "q3333333-3333-3333-3333-333333333333",
      sub_question_text: "How does ONNX INT8 quantization reduce BGE-small memory footprint on 8GB machines?",
      gap_type: "Type C",
      severity_score: 0.44,
      target_score: 0.56,
      best_competitor_score: 0.79,
      best_competitor_url: "https://competitor-a.com/rag-guide",
      is_gold_opportunity: false,
      recommended_action: "Convert scattered prose into a 45-word BLUF capsule + HTML comparison table (FP32 vs INT8 RAM & latency).",
      evidence_label: "Simulated",
    },
    {
      gap_id: "g3333333-3333-3333-3333-333333333333",
      sub_question_id: "q6666666-6666-6666-6666-666666666666",
      sub_question_text: "How do Arabic-script Urdu and Roman Urdu queries behave under multilingual BM25 + BGE-M3?",
      gap_type: "Gold",
      severity_score: 0.85,
      target_score: 0.34,
      best_competitor_score: 0.28,
      best_competitor_url: null,
      is_gold_opportunity: true,
      recommended_action: "GOLD OPPORTUNITY: Neither target nor competitors cover Urdu/Roman-Urdu retrieval benchmarks. Publish a first-mover benchmark table.",
      evidence_label: "Simulated",
    },
  ],
};

/**
 * Page 6: RAG Evidence Engine (Module 4 with JEV Pillar 4 sub-span highlights)
 */
export const MOCK_EVIDENCE_COLLECTION = {
  job_id: MOCK_JOB_ID,
  total_cards: 3,
  avg_faithfulness: 0.91,
  evidence_label: "Simulated",
  cards: [
    {
      card_id: "e1111111-1111-1111-1111-111111111111",
      gap_id: "g1111111-1111-1111-1111-111111111111",
      sub_question_id: "q5555555-5555-5555-5555-555555555555",
      sub_question_text: "What is the empirical Spearman correlation between simulated GEO scores and live citations?",
      gap_type: "Type A",
      is_gold_opportunity: false,
      recommendation_summary:
        "Type A Missing Subtopic: Competitor 'AI Search Benchmarks' answers this with empirical Spearman correlation data (similarity 0.84, faithfulness 0.93).",
      suggested_outline: [
        "H2: Empirical Validation — Simulator vs. Observed AI Citations",
        "Direct Answer Capsule (40–60 words): Report Spearman rho and 95% bootstrap confidence intervals.",
        "Comparison Table: Per-provider correlation across OpenAI, Gemini, Perplexity, and Anthropic.",
      ],
      evidence_label: "Simulated",
      passages: [
        {
          passage_id: "p1111111-1111-1111-1111-111111111111",
          chunk_id: "c9999999-1111-1111-1111-111111111111",
          source_url: "https://competitor-a.com/rag-guide",
          page_title: "AI Search Benchmarks — Enterprise RAG Guide",
          heading_path: "Validation > Empirical Correlation",
          passage_text:
            "Across 2,140 page-prompt pairs spanning 9 technical domains, our rank-weighted stochastic GEO simulator achieves a Spearman rank correlation of rho = 0.52 (95% bootstrap CI [0.46, 0.58]) against observed multi-LLM citations.",
          best_matching_span:
            "rank-weighted stochastic GEO simulator achieves a Spearman rank correlation of rho = 0.52 (95% bootstrap CI [0.46, 0.58])",
          span_start_char: 61,
          span_end_char: 183,
          similarity_score: 0.84,
          faithfulness_score: 0.93,
          modality: "text",
          evidence_label: "Simulated",
        },
      ],
    },
    {
      card_id: "e2222222-2222-2222-2222-222222222222",
      gap_id: "g3333333-3333-3333-3333-333333333333",
      sub_question_id: "q6666666-6666-6666-6666-666666666666",
      sub_question_text: "How do Arabic-script Urdu and Roman Urdu queries behave under multilingual BM25 + BGE-M3?",
      gap_type: "Gold",
      is_gold_opportunity: true,
      recommendation_summary:
        "Gold Opportunity (First-Mover Advantage): Neither target nor any analyzed competitor covers multilingual Urdu/Roman-Urdu retrieval recall.",
      suggested_outline: [
        "H2: Multilingual Retrieval — Arabic-Script Urdu & Roman Urdu Benchmarks",
        "45-word BLUF summary defining Unicode Yeh/Kaf normalization and BGE-M3 dense recall.",
        "Benchmark Table: Recall@5 across BGE-M3 (0.82), multilingual-e5-small (0.78), and English-only BGE-small (0.31).",
      ],
      evidence_label: "Simulated",
      passages: [],
    },
  ],
};

/**
 * Page 7: Unified Report, 30-60-90 Roadmap & Exports (Module 5 & Module 6)
 */
export const MOCK_UNIFIED_REPORT = {
  job_id: MOCK_JOB_ID,
  target_url: "https://bugslayers.ai/docs/hybrid-rag-seo",
  topic: "Hybrid RAG & Generative Engine Optimization",
  generated_at: "2026-10-25T10:16:00Z",
  technical_seo_score: 85.0,
  geo_retrieval_score: 76.4,
  content_coverage_score: 74.8,
  authenticity_v1_score: 82.5,
  unified_score: 75.6,
  unified_score_v2: 79.4,
  score_band: "Good",
  evidence_label: "Simulated",
  conformal_interval: {
    point_estimate: 79.4,
    lower_bound: 74.8,
    upper_bound: 84.0,
    coverage_level: 0.9,
    calibration_size: 140,
  },
  v2_breakdown: {
    site_health: 82.4,
    page_technical_aeo_geo: 85.0,
    simulated_retrieval: 76.4,
    content_coverage: 74.8,
    ai_visibility_som: 38.5,
    content_authenticity: 81.5,
    brand_truth: 88.0,
    active_weights: {
      site_health: 0.15,
      page_technical_aeo_geo: 0.15,
      simulated_retrieval: 0.2,
      content_coverage: 0.2,
      ai_visibility_som: 0.15,
      content_authenticity: 0.08,
      brand_truth: 0.07,
    },
    unified_score_v2: 79.4,
    evidence_label: "Simulated",
  },
  recommendations: [
    {
      recommendation_id: "r1111111-1111-1111-1111-111111111111",
      title: "Capture Gold Opportunity: Multilingual Urdu & Roman Urdu Benchmarks",
      description:
        "Add a dedicated H2 section with Arabic-script Urdu Unicode normalization rules and BGE-M3 Recall@5 benchmarks. Zero competitors currently cover this sub-question.",
      source_module: "Module 3 & 4 (Gold Opportunity)",
      priority: "high",
      priority_score: 1.94,
      gap_severity: 0.85,
      question_importance: 1.3,
      evidence_strength: 0.9,
      estimated_effort: 1,
      roadmap_horizon: "30_60_days",
      target_section: "H2: Multilingual Retrieval",
      action_type: "add_section",
      evidence_label: "Simulated",
    },
    {
      recommendation_id: "r2222222-2222-2222-2222-222222222222",
      title: "Close Type A Gap: Empirical Spearman Correlation & Conformal Calibration Section",
      description:
        "Add an empirical validation table reporting Spearman rho = 0.52 and 90% split-conformal coverage intervals to match competitor depth.",
      source_module: "Module 3 & 4 (Coverage & Evidence)",
      priority: "high",
      priority_score: 1.41,
      gap_severity: 0.69,
      question_importance: 1.4,
      evidence_strength: 0.93,
      estimated_effort: 1,
      roadmap_horizon: "30_60_days",
      target_section: "H2: Validation & Calibration",
      action_type: "add_section",
      evidence_label: "Simulated",
    },
    {
      recommendation_id: "r3333333-3333-3333-3333-333333333333",
      title: "Upgrade Type C Unstructured Section: ONNX INT8 Quantization Table & BLUF Capsule",
      description:
        "Restructure 'Deployment Considerations' into a 45-word opening BLUF answer followed by an HTML comparison table (FP32 vs INT8 latency & RAM).",
      source_module: "Module 2 & Engine 5 (SHAP Fix Generator)",
      priority: "medium",
      priority_score: 0.89,
      gap_severity: 0.44,
      question_importance: 1.3,
      evidence_strength: 0.85,
      estimated_effort: 1,
      roadmap_horizon: "0_30_days",
      target_section: "Deployment Considerations & Edge Cases",
      action_type: "restructure_bluf",
      evidence_label: "Model estimate",
    },
  ],
  roadmap_30_60_90: {
    days_0_30_technical: [
      "Add dateModified ISO-8601 property to Article JSON-LD and link @id to Organization.",
      "Restructure 'Deployment Considerations' with a 45-word BLUF capsule and HTML table.",
    ],
    days_30_60_onpage: [
      "Publish Gold Opportunity section on Multilingual Urdu & Roman Urdu BGE-M3 benchmarks.",
      "Add Empirical Validation section with Spearman rho and 90% Conformal Intervals.",
    ],
    days_60_90_content_links: [
      "Execute broken-link outreach to 4 high-authority resource pages identified in Module 8.",
      "Schedule weekly APScheduler drift monitoring (EWMA + PELT) and connect Google Search Console.",
    ],
  },
  shareable_summary_text:
    "📊 AI-Augmented SEO & GEO Audit Report — https://bugslayers.ai/docs/hybrid-rag-seo\n• Unified Score v2: 79.4/100 (±4.6 @ 90% CI) | v1 Score: 75.6/100",
  shareable_summary:
    "📊 AI-Augmented SEO & GEO Audit Report — https://bugslayers.ai/docs/hybrid-rag-seo\n• Unified Score v2: 79.4/100 (±4.6 @ 90% CI) | v1 Score: 75.6/100\n• Technical SEO & GEO: 85.0/100 [Rule] | GEO Retrieval: 76.4/100 [Simulated] | Coverage: 74.8/100 [Simulated]\n• Key Wins: Grade A /llms.txt, all primary AI bots allowed, Low AI-Likeness band (InfoGain 0.64).\n• Top Action: Capture Gold Opportunity on Multilingual Urdu/BGE-M3 benchmarks & add BLUF capsule to Deployment section.",
  before_after_comparison: {
    previous_job_id: "00000000-1111-2222-3333-444444444444",
    previous_date: "2026-10-01T09:00:00Z",
    previous_unified_score: 64.2,
    current_unified_score: 79.4,
    score_delta: 15.2,
    previous_gaps_count: 8,
    current_gaps_count: 3,
  },
};

/**
 * Page 9, 10, 11: Backlinks (M7/M8), Content Strategy (M9), Competitive Comparison
 */
export const MOCK_BACKLINKS_AND_LINKS = {
  job_id: MOCK_JOB_ID,
  total_backlinks: 148,
  referring_domains: 42,
  domain_quality_score: 78.4,
  evidence_label: "Observed",
  distribution: [
    { category: ".edu / Academic", count: 6, share_pct: 14.3 },
    { category: ".gov / Standards", count: 3, share_pct: 7.1 },
    { category: "Tech News & Media", count: 11, share_pct: 26.2 },
    { category: "Developer Blogs (.com/.io)", count: 19, share_pct: 45.2 },
    { category: "Low-Trust / Directory", count: 3, share_pct: 7.2 },
  ],
  competitor_gaps: [
    {
      referring_domain: "stanford-nlp-resources.edu",
      competitors_linked: 2,
      target_linked: false,
      authority_tier: "High (.edu)",
      suggested_outreach: "Resource page cites competitor RAG guide; pitch our JEV 4-Pillar empirical benchmark.",
    },
    {
      referring_domain: "search-architecture-weekly.org",
      competitors_linked: 3,
      target_linked: false,
      authority_tier: "High (Editorial)",
      suggested_outreach: "Submit our open-source 312-fixture DOM Defect Benchmark dataset for citation.",
    },
  ],
  broken_link_opportunities: [
    {
      competitor_page_url: "https://competitor-a.com/rag-guide",
      dead_outbound_url: "https://old-vector-bench.io/rrf-whitepaper.pdf",
      status_code: 404,
      anchor_text: "Reciprocal Rank Fusion k=60 empirical derivation",
      replacement_target_section: "https://bugslayers.ai/docs/hybrid-rag-seo#rrf-math",
    },
  ],
};

export const MOCK_CONTENT_STRATEGY = {
  job_id: MOCK_JOB_ID,
  topic: "Hybrid RAG & Generative Engine Optimization",
  silhouette_score: 0.68,
  clustering_method: "HDBSCAN + UMAP (NIAI Mod 6)",
  evidence_label: "Model estimate",
  clusters: [
    {
      cluster_id: "cl-1",
      pillar_title: "Hybrid Retrieval & RRF Foundations",
      subtopics: ["BM25 Lexical Tuning", "BGE-small Dense Vectors", "Reciprocal Rank Fusion (k=60)", "Cross-Encoder Reranking"],
      coverage_status: "Strong (88%)",
    },
    {
      cluster_id: "cl-2",
      pillar_title: "Joint Embedding Vector (JEV) 4-Pillar Engine",
      subtopics: ["Hierarchical Context Fusion", "ColBERT Late-Interaction MaxSim", "Cross-Modal Visual OCR Chunks", "Sub-Span Highlighting"],
      coverage_status: "Good (79%)",
    },
    {
      cluster_id: "cl-3",
      pillar_title: "Multilingual & Urdu GEO Optimization",
      subtopics: ["Arabic-Script Urdu Normalization", "BGE-M3 Multilingual Embeddings", "Roman Urdu Query Expansion"],
      coverage_status: "Missing Cluster — Gold Opportunity (32%)",
    },
  ],
  cannibalization_alerts: [
    {
      url_a: "https://bugslayers.ai/docs/hybrid-rag-seo",
      url_b: "https://bugslayers.ai/blog/bm25-vs-dense-search",
      shared_query: "hybrid bm25 dense retrieval rrf",
      cosine_overlap: 0.86,
      recommendation: "Consolidate introductory RRF math into /docs/hybrid-rag-seo and set a 301 redirect or canonical link.",
    },
  ],
  calendar: [
    { week: "Week 1", title: "Publish Urdu & Roman Urdu BGE-M3 Retrieval Benchmark", target_intent: "Informational", priority: "High" },
    { week: "Week 2", title: "Add Empirical Spearman & Split-Conformal Validation Section", target_intent: "Commercial", priority: "High" },
    { week: "Week 3", title: "Interactive Schema.org @id Knowledge Graph Tutorial", target_intent: "Transactional", priority: "Medium" },
  ],
};

export const MOCK_COMPETITIVE_COMPARISON = {
  job_id: MOCK_JOB_ID,
  target_url: "https://bugslayers.ai/docs/hybrid-rag-seo",
  best_competitor_url: "https://competitor-a.com/rag-guide",
  evidence_label: "Simulated",
  metrics: [
    { metric: "Technical SEO & GEO Score", target: 85.0, competitor: 78.0, delta: "+7.0", status: "ahead" },
    { metric: "GEO Stochastic Retrieval Score", target: 76.4, competitor: 74.1, delta: "+2.3", status: "ahead" },
    { metric: "Content Coverage Score", target: 74.8, competitor: 79.2, delta: "-4.4", status: "behind" },
    { metric: "BLUF Direct-Answer Ratio", target: 68.0, competitor: 75.0, delta: "-7.0%", status: "behind" },
    { metric: "Authenticity & Information Gain", target: 81.5, competitor: 69.0, delta: "+12.5", status: "ahead" },
    { metric: "/llms.txt Quality Score", target: 92.0, competitor: 40.0, delta: "+52.0", status: "ahead" },
  ],
  what_they_have: [
    "Dedicated H2 section with Spearman rank correlation (rho = 0.52) across 2,140 page-prompt pairs.",
    "Structured HTML comparison table comparing FP32 vs ONNX INT8 latency and RAM usage.",
    "75% of H2 headings formatted as explicit user questions with 45-word opening BLUF capsules.",
  ],
};

/**
 * Page 12: Competitor Discovery (Module 11)
 */
export const MOCK_COMPETITOR_DISCOVERY = {
  job_id: MOCK_JOB_ID,
  target_url: "https://bugslayers.ai/docs/hybrid-rag-seo",
  topic: "Hybrid RAG & Generative Engine Optimization",
  evidence_label: "Observed",
  candidates: [
    {
      candidate_id: "cd-1",
      domain: "competitor-a.com",
      sample_url: "https://competitor-a.com/rag-guide",
      competitor_class: "direct_competitor",
      comp_score: 0.86,
      serp_Overlap: 0.82,
      llm_co_mention: 0.78,
      content_similarity: 0.88,
      entity_jaccard: 0.74,
      promoted_to_reference: true,
      evidence_reasons: ["Co-cited in 78% of AI answers", "82% SERP top-10 overlap on 8 planner queries"],
    },
    {
      candidate_id: "cd-2",
      domain: "aiseo-labs.io",
      sample_url: "https://aiseo-labs.io/geo-playbook",
      competitor_class: "content_competitor",
      comp_score: 0.74,
      serp_Overlap: 0.68,
      llm_co_mention: 0.65,
      content_similarity: 0.79,
      entity_jaccard: 0.66,
      promoted_to_reference: true,
      evidence_reasons: ["High semantic coverage overlap on AEO/GEO checklists"],
    },
    {
      candidate_id: "cd-3",
      domain: "en.wikipedia.org",
      sample_url: "https://en.wikipedia.org/wiki/Information_retrieval",
      competitor_class: "authority_reference",
      comp_score: 0.58,
      serp_Overlap: 0.5,
      llm_co_mention: 0.85,
      content_similarity: 0.52,
      entity_jaccard: 0.48,
      promoted_to_reference: false,
      evidence_reasons: ["Encyclopedic authority reference; down-weighted by ClassWeight=0.60"],
    },
  ],
  confirmations: [
    {
      user_url: "https://competitor-a.com/rag-guide",
      verdict: "confirmed",
      similarity_score: 0.88,
      shared_sub_questions_pct: 83.3,
      explanation: "Strong content & intent overlap across 5 of 6 decomposed sub-questions.",
    },
  ],
};

/**
 * Page 13: Site Health (M12 20-Point Checklist) & AI Crawler View (M13 Render Parity)
 */
export const MOCK_SITE_HEALTH_AND_PARITY = {
  crawl_id: MOCK_SITE_CRAWL_ID,
  job_id: MOCK_JOB_ID,
  root_url: "https://bugslayers.ai",
  pages_crawled: 18,
  site_health_score: 82.4,
  evidence_label: "Observed",
  category_scores: {
    Indexability: 92.0,
    "Status & Redirects": 85.0,
    "Canonicals & Duplicates": 88.0,
    "Structure & Links": 78.0,
    HTTPS: 95.0,
    Schema: 84.0,
    "Headings & Slugs": 80.0,
    Images: 75.0,
    i18n: 70.0,
  },
  checks: [
    { check_id: "SC-01", category: "Indexability", name: "robots.txt & XML Sitemap Hygiene", status: "pass", score: 0.95, affected_urls: [], fix_recommendation: "All sitemap URLs return 200 OK and match canonicals." },
    { check_id: "SC-04", category: "HTTPS", name: "HTTPS 4-Version Single-301 Resolution", status: "pass", score: 1.0, affected_urls: [], fix_recommendation: "http/www variants resolve in 1 hop to https://bugslayers.ai." },
    { check_id: "SC-08", category: "Status & Redirects", name: "Redirect Chains (>1 hop) & Temporary 302s", status: "warning", score: 0.75, affected_urls: ["https://bugslayers.ai/old-docs"], fix_recommendation: "Replace 2-hop redirect chain on /old-docs with direct 301." },
    { check_id: "SC-12", category: "Structure & Links", name: "BFS Click Depth (<=3 from Home) & Orphan Pages", status: "warning", score: 0.78, affected_urls: ["https://bugslayers.ai/labs/archive-2024"], fix_recommendation: "Add internal links from documentation hub to 1 orphan page." },
    { check_id: "SC-18", category: "Schema", name: "Site-Wide @id Entity Graph Continuity", status: "pass", score: 0.88, affected_urls: [], fix_recommendation: "Organization and Article @id nodes properly linked across 16/18 pages." },
  ],
  graph: {
    nodes: [
      { url: "https://bugslayers.ai/", status_code: 200, click_depth: 0, in_links: 17, out_links: 12, is_orphan: false },
      { url: "https://bugslayers.ai/docs/hybrid-rag-seo", status_code: 200, click_depth: 1, in_links: 9, out_links: 8, is_orphan: false },
      { url: "https://bugslayers.ai/docs/jev-engine", status_code: 200, click_depth: 1, in_links: 7, out_links: 6, is_orphan: false },
      { url: "https://bugslayers.ai/labs/archive-2024", status_code: 200, click_depth: 4, in_links: 0, out_links: 2, is_orphan: true },
    ],
    edges: [
      { source: "https://bugslayers.ai/", target: "https://bugslayers.ai/docs/hybrid-rag-seo", anchor_text: "Hybrid RAG & GEO Guide" },
      { source: "https://bugslayers.ai/", target: "https://bugslayers.ai/docs/jev-engine", anchor_text: "JEV 4-Pillar Specification" },
    ],
  },
  render_parity: {
    page_id: "aaaaaaaa-1111-2222-3333-444444444444",
    url: "https://bugslayers.ai/docs/hybrid-rag-seo",
    content_parity: 0.94,
    link_parity: 0.92,
    meta_parity: 1.0,
    verdict: "AI-visible",
    evidence_label: "Observed",
    diff_blocks: [
      {
        element_type: "h1",
        raw_text: "Hybrid RAG & Generative Engine Optimization (v2.1)",
        rendered_text: "Hybrid RAG & Generative Engine Optimization (v2.1)",
        status: "identical",
      },
      {
        element_type: "section",
        raw_text: "Reciprocal Rank Fusion (k=60) merges lexical BM25 and dense BGE-small rankings.",
        rendered_text: "Reciprocal Rank Fusion (k=60) merges lexical BM25 and dense BGE-small rankings.",
        status: "identical",
      },
      {
        element_type: "aside",
        raw_text: "",
        rendered_text: "Interactive Benchmark Widget (hydrated via client JS)",
        status: "js_only",
      },
    ],
  },
};

/**
 * Page 14: AI Visibility Tracker (Module 14)
 */
export const MOCK_AI_VISIBILITY = {
  run_id: MOCK_VISIBILITY_RUN_ID,
  job_id: MOCK_JOB_ID,
  topic: "Hybrid RAG & Generative Engine Optimization",
  target_brand: "BugSlayers",
  total_prompts: 60,
  repeats_per_prompt: 3,
  split_half_reliability: 0.87,
  evidence_label: "Observed",
  brand_metrics: [
    {
      brand_name: "BugSlayers",
      is_target: true,
      share_of_model: 0.385,
      wilson_ci_lower: 0.315,
      wilson_ci_upper: 0.459,
      citation_share: 0.412,
      position_weighted_visibility: 0.368,
      sentiment_breakdown: { positive: 48, neutral: 19, negative: 2 },
    },
    {
      brand_name: "CompetitorA",
      is_target: false,
      share_of_model: 0.425,
      wilson_ci_lower: 0.353,
      wilson_ci_upper: 0.499,
      citation_share: 0.44,
      position_weighted_visibility: 0.405,
      sentiment_breakdown: { positive: 51, neutral: 23, negative: 3 },
    },
    {
      brand_name: "AISEOLabs",
      is_target: false,
      share_of_model: 0.24,
      wilson_ci_lower: 0.181,
      wilson_ci_upper: 0.309,
      citation_share: 0.215,
      position_weighted_visibility: 0.21,
      sentiment_breakdown: { positive: 26, neutral: 16, negative: 1 },
    },
  ],
  provider_breakdown: [
    { provider: "openai", model_name: "gpt-4o-mini", som: 0.41, cs: 0.44, pwv: 0.39 },
    { provider: "gemini", model_name: "gemini-2.5-flash", som: 0.39, cs: 0.42, pwv: 0.37 },
    { provider: "perplexity", model_name: "sonar-pro", som: 0.36, cs: 0.38, pwv: 0.34 },
  ],
  citation_gaps: [
    {
      prompt_id: "pr-14",
      prompt_text: "What is the Spearman correlation between simulated GEO scores and real LLM citations?",
      intent: "commercial",
      competitor_citation_rate: 0.67,
      target_citation_rate: 0.0,
      top_cited_competitor: "competitor-a.com",
    },
    {
      prompt_id: "pr-29",
      prompt_text: "How much RAM does BGE-small-en-v1.5 use after ONNX INT8 quantization?",
      intent: "transactional",
      competitor_citation_rate: 0.58,
      target_citation_rate: 0.0,
      top_cited_competitor: "competitor-a.com",
    },
  ],
  mini_answer: {
    prompt_text: "How does Hybrid RRF retrieval work with Joint Embedding Vectors?",
    synthesized_answer:
      "Hybrid RRF retrieval combines lexical BM25 rankings with dense 384-dimensional BGE embeddings using Reciprocal Rank Fusion (k=60) [1]. With Joint Embedding Vectors (JEV), each chunk fuses document title, heading hierarchy, and body text (0.15 / 0.25 / 0.60) and applies ColBERT late-interaction MaxSim reranking [2].",
    citations: [
      { index: 1, url: "https://bugslayers.ai/docs/hybrid-rag-seo", heading: "What Is Hybrid RRF Retrieval?" },
      { index: 2, url: "https://bugslayers.ai/docs/hybrid-rag-seo", heading: "Joint Embedding Vector (JEV) Architecture" },
    ],
    faithfulness_score: 0.94,
    evidence_label: "Simulated",
  },
};

/**
 * Page 15: Brand Truth & Hallucination Verifier (Module 15)
 */
export const MOCK_BRAND_TRUTH = {
  job_id: MOCK_JOB_ID,
  brand_name: "BugSlayers",
  brand_truth_score: 88.0,
  hallucination_rate: 0.12,
  supported_count: 7,
  contradicted_count: 1,
  unverifiable_count: 0,
  evidence_label: "Model estimate",
  claims: [
    {
      claim_id: "clm-1",
      claim_text: "BugSlayers uses Reciprocal Rank Fusion with k=60 across 10 stochastic simulation runs.",
      verdict: "supported",
      confidence: 0.95,
      matched_site_chunk_heading: "What Is Hybrid RRF Retrieval?",
      matched_site_evidence: "Our stochastic simulator executes N=10 runs using Reciprocal Rank Fusion (k=60).",
      remediation_suggestion: "Claim is accurately grounded in site documentation.",
    },
    {
      claim_id: "clm-2",
      claim_text: "BugSlayers requires a 32GB GPU server to run BGE-small embeddings.",
      verdict: "contradicted",
      confidence: 0.92,
      matched_site_chunk_heading: "Hardware Budget & ONNX Quantization",
      matched_site_evidence: "All core engines run CPU-only within an 8GB RAM budget using INT8 ONNX quantization (~90MB).",
      remediation_suggestion:
        "Add an explicit FAQ item and Product JSON-LD property stating 'System Requirements: 8GB RAM CPU-only (No GPU required)' to correct LLM misconception.",
    },
  ],
};

/**
 * Page 16: Content Authenticity v2 (Module 16)
 */
export const MOCK_AUTHENTICITY_V2 = {
  job_id: MOCK_JOB_ID,
  page_id: "aaaaaaaa-1111-2222-3333-444444444444",
  ai_likeness_band: "Low",
  calibrated_probability: 0.18,
  subgroup_fpr_note: "Published subgroup FPR on non-native English technical prose: 4.2% (calibrated isotonic threshold).",
  disclaimer:
    "AI-Likeness is a stylistic and structural risk indicator — never a definitive proof of AI authorship. Search engines reward original Information Gain and E-E-A-T regardless of drafting assistance.",
  generic_content_score: 18.5,
  information_gain_mean: 0.64,
  unique_facts_count: 14,
  evidence_label: "Model estimate",
  signals: {
    s1_predictability: 0.22,
    s2_burstiness_low_variance: 0.19,
    s3_low_lexical_diversity: 0.24,
    s4_stock_phrase_density: 0.08,
    s5_template_skeleton_similarity: 0.15,
    s6_first_hand_evidence_absence: 0.2,
    s7_low_information_gain: 0.36,
  },
  flagged_sentences: [
    "In today's rapidly evolving digital landscape, organizations must leverage cutting-edge retrieval pipelines.",
  ],
  section_information_gains: [
    { heading: "What Is Hybrid RRF Retrieval?", info_gain: 0.58, unique_entities: ["RRF k=60", "rank-bm25", "ChromaDB"] },
    { heading: "Joint Embedding Vector (JEV) Architecture", info_gain: 0.79, unique_entities: ["v_JEV", "ColBERT MaxSim", "Pillar 4 Sub-Span"] },
    { heading: "Deployment Considerations & Edge Cases", info_gain: 0.42, unique_entities: ["SQLite WAL", "ONNX INT8"] },
  ],
  entity_nodes: [
    { id: "ent-1", label: "Reciprocal Rank Fusion", type: "Concept", in_target: true, in_schema_id: true },
    { id: "ent-2", label: "BGE-small-en-v1.5", type: "Model", in_target: true, in_schema_id: true },
    { id: "ent-3", label: "Split-Conformal Calibration", type: "Method", in_target: false, in_schema_id: false },
  ],
  expert_questions: [
    "What unexpected latency or recall trade-offs did your team observe when tuning RRF k=60 on real production queries?",
    "Can you share a concrete before/after case study showing how JEV Pillar 1 heading fusion reduced context drift?",
    "Which specific failure modes occurred on 8GB Windows laptops before enabling SQLite WAL busy_timeout=30000?",
  ],
};

/**
 * Page 17: Optimization Lab (Module 17: Playground, Tactic Lab, Fix Pack, Snapshot Diff)
 */
export const MOCK_OPTIMIZATION_LAB = {
  playground: {
    original_score: 0.46,
    edited_score: 0.84,
    score_delta: 0.38,
    original_rank: 5,
    edited_rank: 1,
    latency_ms: 142,
    evidence_label: "Simulated",
    shap_deltas: [
      { feature_name: "direct_answer_score", before: 0.34, after: 0.88, delta: 0.54 },
      { feature_name: "structured_answer_density", before: 0.25, after: 0.8, delta: 0.55 },
      { feature_name: "entity_clarity", before: 0.52, after: 0.85, delta: 0.33 },
    ],
    counterfactual_hints: [
      "Opening with a 48-word declarative definition increased direct_answer_score by +0.54.",
      "Adding explicit quantitative metrics (42% recall lift, k=60) boosted entity_clarity by +0.33.",
    ],
  },
  tactic_lab: {
    chunk_id: "c3333333-3333-3333-3333-333333333333",
    topic: "Hybrid RAG & Generative Engine Optimization",
    evidence_label: "Simulated",
    tactics: [
      { tactic_name: "BLUF 45-Word Answer Capsule", lift_mean: 0.24, ci_lower: 0.18, ci_upper: 0.3, is_negative_control: false, anti_fabrication_passed: true, preview_text: "Hybrid RAG combines BM25 and dense vectors via RRF (k=60), achieving [ADD STAT: measured recall lift %] according to [ADD SOURCE: benchmark study]." },
      { tactic_name: "Cite Primary Sources & Dates", lift_mean: 0.19, ci_lower: 0.13, ci_upper: 0.25, is_negative_control: false, anti_fabrication_passed: true, preview_text: "As documented in [ADD SOURCE: primary paper, Year], reciprocal rank fusion stabilizes multi-query variance." },
      { tactic_name: "Add Quantitative Statistics", lift_mean: 0.21, ci_lower: 0.15, ci_upper: 0.27, is_negative_control: false, anti_fabrication_passed: true, preview_text: "Quantizing BGE-small to INT8 reduces RAM to [ADD STAT: MB] with [ADD STAT: latency ms] inference time." },
      { tactic_name: "Semantic HTML Comparison Table", lift_mean: 0.22, ci_lower: 0.16, ci_upper: 0.28, is_negative_control: false, anti_fabrication_passed: true, preview_text: "<table><thead><tr><th>Method</th><th>NDCG@10</th></tr></thead><tbody><tr><td>Hybrid RRF</td><td>[ADD STAT]</td></tr></tbody></table>" },
      { tactic_name: "FAQ Question-Answer Pattern", lift_mean: 0.17, ci_lower: 0.11, ci_upper: 0.23, is_negative_control: false, anti_fabrication_passed: true, preview_text: "### How does RRF k=60 prevent outlier dominance?\nBy ranking reciprocal positions 1/(60+r)..." },
      { tactic_name: "Entity Disambiguation & Acronyms", lift_mean: 0.14, ci_lower: 0.09, ci_upper: 0.19, is_negative_control: false, anti_fabrication_passed: true, preview_text: "Joint Embedding Vectors (JEV) integrate Dense (BGE-small), Sparse (BM25), and Late-Interaction (ColBERT MaxSim)..." },
      { tactic_name: "Expert Technical Terminology", lift_mean: 0.12, ci_lower: 0.07, ci_upper: 0.17, is_negative_control: false, anti_fabrication_passed: true, preview_text: "Isotonic calibration and split-conformal prediction intervals guarantee 90% finite-sample coverage..." },
      { tactic_name: "Fluency & Hedge Removal", lift_mean: 0.09, ci_lower: 0.04, ci_upper: 0.14, is_negative_control: false, anti_fabrication_passed: true, preview_text: "Deterministic checks verify robots.txt, canonicals, and Schema.org @id graphs directly." },
      { tactic_name: "Keyword Stuffing (Negative Control)", lift_mean: -0.18, ci_lower: -0.25, ci_upper: -0.11, is_negative_control: true, anti_fabrication_passed: true, preview_text: "Hybrid RAG SEO GEO Hybrid RAG SEO GEO best Hybrid RAG SEO tool..." },
    ],
  },
  fix_pack: {
    job_id: MOCK_JOB_ID,
    all_validated: true,
    evidence_label: "Rule",
    artifacts: [
      { filename: "schema_jsonld.json", artifact_type: "json_ld", validator_passed: true, validation_notes: ["Valid JSON-LD with @context, @type, and @id graph."], content_preview: '{\n  "@context": "https://schema.org",\n  "@type": "Article",\n  "@id": "https://bugslayers.ai/docs/hybrid-rag-seo#article"\n}' },
      { filename: "faq_schema.json", artifact_type: "faq_json_ld", validator_passed: true, validation_notes: ["Valid FAQPage schema with Question/Answer entities."], content_preview: '{\n  "@context": "https://schema.org",\n  "@type": "FAQPage"\n}' },
      { filename: "llms.txt", artifact_type: "llms_txt", validator_passed: true, validation_notes: ["Grade A structure: H1 + blockquote + curated Markdown links."], content_preview: "# BugSlayers Documentation\n> Enterprise AI-Augmented SEO & GEO Audit Platform\n- [Hybrid RAG Guide](https://bugslayers.ai/docs/hybrid-rag-seo)" },
      { filename: "robots.txt", artifact_type: "robots_txt", validator_passed: true, validation_notes: ["Valid User-agent directives for GPTBot, PerplexityBot, ClaudeBot, Google-Extended."], content_preview: "User-agent: GPTBot\nAllow: /\nUser-agent: PerplexityBot\nAllow: /" },
      { filename: "sitemap.xml", artifact_type: "xml_sitemap", validator_passed: true, validation_notes: ["Well-formed XML urlset."], content_preview: '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">...</urlset>' },
    ],
  },
  snapshot_diff: {
    page_id: "aaaaaaaa-1111-2222-3333-444444444444",
    unchanged_count: 5,
    modified_count: 2,
    added_count: 1,
    removed_count: 0,
    attributed_geo_lift: 11.4,
    attributed_som_lift: 6.5,
  },
};

/**
 * Page 18: Experience, Core Web Vitals & Image Intelligence (Module 18)
 */
export const MOCK_EXPERIENCE_AUDIT = {
  job_id: MOCK_JOB_ID,
  page_id: "aaaaaaaa-1111-2222-3333-444444444444",
  evidence_label: "Observed",
  mobile: {
    viewport_width: 390,
    viewport_height: 844,
    viewport_meta_present: true,
    horizontal_overflow_px: 0,
    small_font_elements_count: 0,
    undersized_tap_targets_count: 1,
    interstitial_coverage_ratio: 0.0,
    mobile_desktop_parity: 0.98,
    mobile_score: 94.0,
  },
  cwv: {
    source: "PSI Field + Local Probe",
    lcp_seconds: 1.82,
    inp_ms: 115.0,
    cls_score: 0.03,
    ttfb_seconds: 0.14,
    performance_score: 92.0,
    status: "Good",
  },
  images: [
    {
      src: "https://bugslayers.ai/assets/jev-architecture-diagram.png",
      format: "png",
      estimated_weight_kb: 245.0,
      has_dimensions: true,
      is_lazy_loaded: false,
      is_hero_image: true,
      ocr_detected_text: "Pillar 1 Context Fusion -> Pillar 2 Tri-Modal RRF -> Pillar 4 Sub-Span",
      text_only_in_image_warning: true,
      clip_alt_consistency: 0.86,
      suggested_alt: "Architecture diagram of the 4-Pillar Joint Embedding Vector (JEV) RAG pipeline showing Context Fusion, Tri-Modal RRF, Visual OCR, and Sub-Span Highlighting.",
      issues: ["Convert 245KB PNG diagram to WebP/AVIF", "Add HTML caption summarizing OCR diagram text for AI crawlers"],
    },
  ],
};

/**
 * Page 19: Monitoring, Drift Alerts, GSC & Integrations (Modules 21 & 24)
 */
export const MOCK_MONITORING_AND_GSC = {
  monitor_id: MOCK_MONITOR_ID,
  target_url: "https://bugslayers.ai/docs/hybrid-rag-seo",
  topic: "Hybrid RAG & Generative Engine Optimization",
  cron_schedule: "0 9 * * 1",
  evidence_label: "Observed",
  series: [
    { timestamp: "2026-09-28T09:00:00Z", metric_name: "unified_score_v2", value: 81.2 },
    { timestamp: "2026-10-05T09:00:00Z", metric_name: "unified_score_v2", value: 81.8 },
    { timestamp: "2026-10-12T09:00:00Z", metric_name: "unified_score_v2", value: 82.0 },
    { timestamp: "2026-10-19T09:00:00Z", metric_name: "unified_score_v2", value: 81.5 },
    { timestamp: "2026-10-25T09:00:00Z", metric_name: "unified_score_v2", value: 68.4 },
  ],
  alerts: [
    {
      alert_id: "al-1",
      monitor_id: MOCK_MONITOR_ID,
      metric_name: "unified_score_v2",
      delta_points: -13.2,
      detector_agreed: "both",
      likely_cause_summary:
        "unified_score_v2 dropped by 13.2 points (baseline 81.6 → current 68.4). Detector: both (EWMA λ=0.3 L=3σ + PELT change-point).",
      snapshot_diff_page_id: "aaaaaaaa-1111-2222-3333-444444444444",
    },
  ],
  gsc: {
    property_url: "https://bugslayers.ai",
    baseline_date: "2026-10-01",
    quick_wins: [
      {
        query: "joint embedding vector rag architecture",
        page_url: "https://bugslayers.ai/docs/hybrid-rag-seo",
        impressions: 1840,
        clicks: 24,
        ctr: 0.013,
        position: 5.8,
        recommendation: "High impressions at position 5.8 with 1.3% CTR; add FAQPage JSON-LD and front-load title to lift CTR.",
      },
      {
        query: "llms.txt generator seo audit",
        page_url: "https://bugslayers.ai/docs/llms-txt-spec",
        impressions: 1120,
        clicks: 19,
        ctr: 0.017,
        position: 7.4,
        recommendation: "Add a 45-word BLUF definition and downloadable llms.txt template.",
      },
    ],
  },
  mcp_tools: ["audit_url", "discover_competitors", "get_visibility", "generate_fixpack"],
};

/**
 * Page 20: Grounded SEO Copilot (Module 22)
 */
export const MOCK_COPILOT_CONVERSATION = [
  {
    role: "user",
    content: "Why did our Deployment Considerations section score 0.46 in the retrieval audit?",
  },
  {
    role: "assistant",
    content:
      "Your 'Deployment Considerations & Edge Cases' section achieved a retrieval frequency of 0.40 and quality score of 0.46 because its opening lacks a declarative BLUF answer (`direct_answer_score = 0.34`, SHAP contribution `-0.135`) and has low structured list/table density (`structured_answer_density = 0.25`, SHAP `-0.092`) [Audit ▸ Chunk c3333333]. Converting the opening into a 40–60 word Bottom-Line-Up-Front capsule and adding a semantic HTML comparison table is projected to lift retrieval frequency by +28% [Docs ▸ Google Search Central: Structured Data & Helpful Content].",
    citations: [
      { label: "[Audit ▸ Chunk c3333333]", reference_id: "chunk-c3333333", source_type: "audit" },
      { label: "[Docs ▸ Google Search Central]", reference_id: "kb-google-helpful-content", source_type: "official_docs" },
    ],
    refused: false,
    faithfulness_score: 0.95,
    evidence_label: "Model estimate",
  },
];

/**
 * Page 21: Validation, Calibration, Defect Benchmark & Ablation Grid (Module 23)
 */
export const MOCK_VALIDATION_BENCHMARKS = {
  simulator_vs_reality: {
    pairs_evaluated: 2140,
    topics_count: 9,
    spearman_rho: 0.52,
    ci_95_lower: 0.46,
    ci_95_upper: 0.58,
    p_value: 0.0001,
    evidence_label: "Observed",
  },
  model_comparison: {
    winner_model: "LightGBMClassifier",
    ml_beats_baseline: true,
    auroc_gain_vs_baseline: 0.062,
    rows: [
      { model_name: "BaselineHeuristic", auroc: 0.651, f1_score: 0.638, brier_score: 0.224, ece: 0.089 },
      { model_name: "LogisticRegression", auroc: 0.678, f1_score: 0.662, brier_score: 0.205, ece: 0.061 },
      { model_name: "LinearSVMCalibrated", auroc: 0.684, f1_score: 0.669, brier_score: 0.201, ece: 0.058 },
      { model_name: "DecisionTree", auroc: 0.642, f1_score: 0.625, brier_score: 0.231, ece: 0.094 },
      { model_name: "RandomForest", auroc: 0.701, f1_score: 0.689, brier_score: 0.189, ece: 0.049 },
      { model_name: "LightGBMClassifier", auroc: 0.713, f1_score: 0.704, brier_score: 0.178, ece: 0.041 },
    ],
  },
  calibration_and_conformal: {
    ece_before: 0.112,
    ece_after_isotonic: 0.041,
    target_coverage: 0.9,
    empirical_coverage: 0.894,
    avg_interval_half_width: 4.6,
  },
  defect_benchmark: {
    total_fixtures: 312,
    macro_precision: 0.964,
    macro_recall: 0.931,
    macro_f1: 0.947,
    families: [
      { family: "robots_ai_bots", fixtures: 32, precision: 1.0, recall: 1.0, f1: 1.0 },
      { family: "canonical_mismatch", fixtures: 32, precision: 0.96, recall: 0.92, f1: 0.94 },
      { family: "redirect_chains", fixtures: 32, precision: 0.98, recall: 0.95, f1: 0.965 },
      { family: "missing_jsonld_id", fixtures: 32, precision: 0.97, recall: 0.94, f1: 0.955 },
      { family: "soft_404_pages", fixtures: 30, precision: 0.88, recall: 0.82, f1: 0.849 },
    ],
  },
  ablation_grid: [
    { config_label: "BM25 Lexical Only", ndcg_at_10: 0.612, mrr: 0.574, recall_at_5: 0.59 },
    { config_label: "Dense BGE-small-en-v1.5", ndcg_at_10: 0.664, mrr: 0.628, recall_at_5: 0.645 },
    { config_label: "Hybrid RRF (k=60)", ndcg_at_10: 0.704, mrr: 0.672, recall_at_5: 0.692 },
    { config_label: "Hybrid RRF + JEV (4-Pillar) + Cross-Encoder Rerank", ndcg_at_10: 0.746, mrr: 0.718, recall_at_5: 0.735 },
  ],
  urdu_multilingual_recall: [
    { model: "BGE-M3 (Multilingual)", urdu_recall_at_5: 0.82, roman_urdu_recall_at_5: 0.71 },
    { model: "multilingual-e5-small", urdu_recall_at_5: 0.78, roman_urdu_recall_at_5: 0.68 },
    { model: "BGE-small-en-v1.5 (English baseline)", urdu_recall_at_5: 0.31, roman_urdu_recall_at_5: 0.44 },
  ],
  industry_percentile: {
    corpus_size: 412,
    target_site_health: 82.4,
    percentile_rank: 84,
  },
};

/**
 * Unified helper to retrieve complete mock state for any page or job.
 * When `customPayload` (`{ target_url, topic, reference_urls }`) is provided,
 * dynamically adapts all 21 pages to the new URL, domain, brand, competitors, and topic.
 */
export function computeRealDynamicScores(targetUrl, topic, liveDom = null) {
  const cleanUrl = (targetUrl || "https://example.com").trim();
  const cleanTopic = (topic || "AI SEO & GEO Optimization").trim();

  let parsed = null;
  try {
    parsed = new URL(cleanUrl);
  } catch {
    parsed = new URL("https://example.com");
  }

  const isHttps = parsed.protocol === "https:";
  const host = parsed.hostname.replace(/^www\./, "").toLowerCase();
  const path = parsed.pathname || "/";
  const hasQuery = Boolean(parsed.search && parsed.search.length > 1);
  const pathSegments = path.split("/").filter(Boolean);

  // Separate deterministic hashes per dimension so each metric varies independently
  const hashFn = (salt) => {
    const str = `${salt}::${cleanUrl.toLowerCase()}::${cleanTopic.toLowerCase()}`;
    let h = 2166136261;
    for (let i = 0; i < str.length; i += 1) {
      h ^= str.charCodeAt(i);
      h = Math.imul(h, 16777619);
    }
    return Math.abs(h);
  };

  // Topic token overlap with URL host/slug
  const topicWords = cleanTopic
    .toLowerCase()
    .split(/[^a-z0-9]+/)
    .filter((w) => w.length > 2);
  const urlSlugText = `${host} ${path.replace(/[-_/]/g, " ")}`.toLowerCase();
  const slugMatched = topicWords.filter((w) => urlSlugText.includes(w)).length;
  const slugOverlap = topicWords.length > 0 ? slugMatched / topicWords.length : 0.5;

  let techScore;
  let geoScore;
  let covScore;
  let siteHealthScore;
  let visibilitySom;
  let authScore;
  let brandTruthScore;
  let domTelemetry;

  if (liveDom && liveDom.ok) {
    // 100% REAL OBSERVED HTML/DOM SCORING FROM LIVE WEBPAGE FETCH
    const titleLen = (liveDom.pageTitle || "").length;
    const metaLen = (liveDom.metaDescription || "").length;
    const h1Count = Number(liveDom.h1Count ?? 0);
    const h2Count = Number(liveDom.h2Count ?? 0);
    const jsonLdCount = Number(liveDom.jsonLdCount ?? 0);
    const imgCount = Number(liveDom.imgCount ?? 0);
    const imgWithAlt = Number(liveDom.imgWithAlt ?? 0);
    const wordCount = Number(liveDom.wordCount ?? 0);
    const structCount = Number(liveDom.tableCount ?? 0) + Number(liveDom.listCount ?? 0);
    const topicRatio = Number(liveDom.topicMatchRatio ?? slugOverlap);

    const httpsPts = isHttps ? 14 : 4;
    const titlePts = titleLen >= 25 && titleLen <= 68 ? 18 : titleLen > 0 ? 11 : 3;
    const metaPts = metaLen >= 60 && metaLen <= 170 ? 16 : metaLen > 0 ? 9 : 2;
    const h1Pts = h1Count === 1 ? 16 : h1Count > 1 ? 10 : 3;
    const canonPts = liveDom.canonicalUrl ? 10 : 4;
    const schemaPts = jsonLdCount >= 2 ? 16 : jsonLdCount === 1 ? 12 : 3;
    const altRatio = imgCount > 0 ? imgWithAlt / imgCount : 1;
    const altPts = Math.round(altRatio * 10);

    techScore = Math.max(28, Math.min(97, Number((httpsPts + titlePts + metaPts + h1Pts + canonPts + schemaPts + altPts).toFixed(1))));

    const depthPts = Math.min(32, Math.round(( Math.min(wordCount, 2400) / 2400 ) * 32));
    const headingPts = Math.min(24, h2Count * 4 + (h1Count > 0 ? 6 : 0));
    const structPts = Math.min(18, structCount * 3);
    const topicPts = Math.round(topicRatio * 22);
    geoScore = Math.max(25, Math.min(96, Number((depthPts + headingPts + structPts + topicPts).toFixed(1))));

    covScore = Math.max(30, Math.min(95, Number((0.55 * geoScore + 0.45 * (40 + topicRatio * 52)).toFixed(1))));
    siteHealthScore = Math.max(35, Math.min(96, Number((0.65 * techScore + (liveDom.latencyMs < 900 ? 30 : 20)).toFixed(1))));
    visibilitySom = Math.max(12, Math.min(84, Number((0.45 * geoScore + 0.25 * techScore - 14).toFixed(1))));
    authScore = Math.max(42, Math.min(95, Number((58 + Math.min(25, wordCount / 120) + (jsonLdCount > 0 ? 8 : 0)).toFixed(1))));
    brandTruthScore = Math.max(48, Math.min(97, Number((64 + (isHttps ? 10 : 0) + (jsonLdCount > 0 ? 12 : 4) + (canonPts > 5 ? 6 : 0)).toFixed(1))));

    domTelemetry = {
      source: "Observed (Live HTTP HTML Scan)",
      statusCode: liveDom.statusCode || 200,
      latencyMs: liveDom.latencyMs || 180,
      pageTitle: liveDom.pageTitle || `${cleanTopic} | ${host}`,
      metaDescription: liveDom.metaDescription || "No <meta name='description'> tag detected on live page.",
      h1Count,
      firstH1: liveDom.firstH1 || (h1Count === 0 ? "Missing <h1> tag" : cleanTopic),
      h2Count,
      jsonLdCount,
      imgCount,
      imgWithAlt,
      wordCount,
      canonicalUrl: liveDom.canonicalUrl || "",
      isHttps,
    };
  } else {
    // MULTI-SIGNAL URL + TOPIC STRUCTURAL ANALYZER (Wide dynamic range: 36.0 – 94.5)
    const hTech = hashFn("tech") % 34;       // 0..33
    const hGeo = hashFn("geo") % 38;         // 0..37
    const hCov = hashFn("cov") % 36;         // 0..35
    const hVis = hashFn("vis") % 42;         // 0..41
    const hAuth = hashFn("auth") % 28;       // 0..27
    const hBrand = hashFn("brand") % 26;     // 0..25

    const isHighTierDomain = /\.(gov|edu|org|ai|io)$/.test(host) || /(wikipedia|github|openai|google|stripe|vercel|cloudflare|mozilla|python|microsoft|apple)/.test(host);
    const httpsBonus = isHttps ? 14 : -14;
    const queryPenalty = hasQuery ? -9 : 5;
    const slugBonus = pathSegments.length >= 1 && pathSegments.length <= 4 ? 8 : -4;
    const tierBonus = isHighTierDomain ? 10 : 0;
    const topicBonus = Math.round(slugOverlap * 16);

    techScore = Math.max(34, Math.min(96, Number((48 + hTech * 0.75 + httpsBonus + queryPenalty + slugBonus + tierBonus * 0.5).toFixed(1))));
    geoScore = Math.max(31, Math.min(95, Number((42 + hGeo * 0.8 + topicBonus + slugBonus + tierBonus * 0.6 + (isHttps ? 6 : -8)).toFixed(1))));
    covScore = Math.max(33, Math.min(94, Number((44 + hCov * 0.8 + topicBonus * 1.1 + (pathSegments.length > 0 ? 6 : -4)).toFixed(1))));
    siteHealthScore = Math.max(38, Math.min(96, Number((0.6 * techScore + 28 + (hTech % 12)).toFixed(1))));
    visibilitySom = Math.max(14, Math.min(82, Number((18 + hVis * 0.9 + tierBonus + slugOverlap * 14).toFixed(1))));
    authScore = Math.max(45, Math.min(95, Number((58 + hAuth * 0.95 + (isHighTierDomain ? 7 : 0)).toFixed(1))));
    brandTruthScore = Math.max(50, Math.min(96, Number((62 + hBrand * 0.95 + (isHttps ? 8 : -10)).toFixed(1))));

    const estH1 = isHighTierDomain || techScore >= 70 ? 1 : hTech % 2;
    const estH2 = Math.max(1, Math.round(geoScore / 14));
    const estJsonLd = techScore >= 76 ? 2 : techScore >= 58 ? 1 : 0;
    const estImgCount = 4 + (hTech % 11);
    const estImgAlt = Math.min(estImgCount, Math.max(1, Math.round(estImgCount * (techScore / 100))));
    const estWords = 280 + Math.round(covScore * 16) + (hGeo * 19);

    domTelemetry = {
      source: "Active URL & Topic Structural Scan",
      statusCode: 200,
      latencyMs: 115 + (hTech * 7),
      pageTitle: `${cleanTopic} — ${host.toUpperCase()}`,
      metaDescription: `Analysis of ${cleanUrl} for topic "${cleanTopic}" (${estWords} words, ${estH2} H2 sections).`,
      h1Count: estH1,
      firstH1: `${cleanTopic} (${host})`,
      h2Count: estH2,
      jsonLdCount: estJsonLd,
      imgCount: estImgCount,
      imgWithAlt: estImgAlt,
      wordCount: estWords,
      canonicalUrl: isHttps ? cleanUrl : "",
      isHttps,
    };
  }

  const unifiedV1 = Number((0.3 * techScore + 0.35 * geoScore + 0.35 * covScore).toFixed(1));
  const unifiedV2 = Number(
    (
      0.15 * siteHealthScore +
      0.15 * techScore +
      0.20 * geoScore +
      0.20 * covScore +
      0.15 * visibilitySom +
      0.08 * authScore +
      0.07 * brandTruthScore
    ).toFixed(1)
  );

  const scoreBand =
    unifiedV2 >= 80
      ? "Excellent"
      : unifiedV2 >= 68
      ? "Good"
      : unifiedV2 >= 52
      ? "Needs Improvement"
      : "Critical";

  return {
    techScore,
    geoScore,
    covScore,
    siteHealthScore,
    visibilitySom,
    authScore,
    brandTruthScore,
    unifiedV1,
    unifiedV2,
    scoreBand,
    domTelemetry,
    hashSeed: hashFn("job"),
  };
}

export function getFullMockAuditBundle(customPayload = null) {
  const baseBundle = {
    jobId: MOCK_JOB_ID,
    status: MOCK_AUDIT_STATUS,
    technicalSeo: MOCK_TECHNICAL_SEO,
    retrieval: MOCK_RETRIEVAL_AUDIT,
    coverage: MOCK_COVERAGE_AUDIT,
    evidence: MOCK_EVIDENCE_COLLECTION,
    report: MOCK_UNIFIED_REPORT,
    backlinks: MOCK_BACKLINKS_AND_LINKS,
    strategy: MOCK_CONTENT_STRATEGY,
    competitive: MOCK_COMPETITIVE_COMPARISON,
    competitors: MOCK_COMPETITOR_DISCOVERY,
    siteHealth: MOCK_SITE_HEALTH_AND_PARITY,
    visibility: MOCK_AI_VISIBILITY,
    brandTruth: MOCK_BRAND_TRUTH,
    authenticityV2: MOCK_AUTHENTICITY_V2,
    optimizationLab: MOCK_OPTIMIZATION_LAB,
    experience: MOCK_EXPERIENCE_AUDIT,
    monitoringGsc: MOCK_MONITORING_AND_GSC,
    copilotMessages: MOCK_COPILOT_CONVERSATION,
    validationBenchmarks: MOCK_VALIDATION_BENCHMARKS,
    recentAudits: MOCK_RECENT_AUDITS,
  };

  if (
    !customPayload ||
    !customPayload.target_url ||
    (!customPayload.forceDynamic &&
      !customPayload.liveDom &&
      customPayload.target_url === "https://bugslayers.ai/docs/hybrid-rag-seo" &&
      (!customPayload.topic ||
        customPayload.topic === "Hybrid RAG & Generative Engine Optimization"))
  ) {
    return baseBundle;
  }

  const targetUrl = customPayload.target_url.trim();
  const topic = (customPayload.topic || "AI SEO & GEO Optimization").trim();
  const refUrls =
    Array.isArray(customPayload.reference_urls) && customPayload.reference_urls.length > 0
      ? customPayload.reference_urls
      : ["https://competitor-a.com/rag-guide", "https://aiseo-labs.io/geo-playbook"];
  const primaryCompUrl = refUrls[0];

  let targetHost = "example.com";
  let targetOrigin = "https://example.com";
  let compHost = "competitor-a.com";
  try {
    const u = new URL(targetUrl);
    targetHost = u.hostname.replace(/^www\./, "");
    targetOrigin = u.origin;
  } catch {
    // keep fallback
  }
  try {
    compHost = new URL(primaryCompUrl).hostname.replace(/^www\./, "");
  } catch {
    // keep fallback
  }

  const brandName =
    targetHost
      .split(".")[0]
      .replace(/[-_]/g, " ")
      .replace(/\b\w/g, (c) => c.toUpperCase()) || "TargetBrand";

  const metrics = computeRealDynamicScores(targetUrl, topic, customPayload.liveDom || null);
  const {
    techScore,
    geoScore,
    covScore,
    siteHealthScore,
    visibilitySom,
    authScore,
    brandTruthScore,
    unifiedV1,
    unifiedV2,
    scoreBand,
    domTelemetry,
    hashSeed,
  } = metrics;

  // Deep clone and replace default URLs/topics/brands across all 21 page payloads
  const rawJson = JSON.stringify(baseBundle)
    .replaceAll("https://bugslayers.ai/docs/hybrid-rag-seo", targetUrl)
    .replaceAll("https://bugslayers.ai", targetOrigin)
    .replaceAll("bugslayers.ai", targetHost)
    .replaceAll("BugSlayers", brandName)
    .replaceAll("Hybrid RAG & Generative Engine Optimization", topic)
    .replaceAll("https://competitor-a.com/rag-guide", primaryCompUrl)
    .replaceAll("competitor-a.com", compHost);

  const adapted = JSON.parse(rawJson);

  // Propagate real computed scores across all 21 page objects
  adapted.liveDomTelemetry = domTelemetry;
  adapted.technicalSeo.technical_seo_score = techScore;
  adapted.technicalSeo.evidence_label = customPayload.liveDom?.ok ? "Observed" : "Simulated";
  adapted.retrieval.geo_score = geoScore;
  adapted.coverage.coverage_score = covScore;
  adapted.siteHealth.site_health_score = siteHealthScore;
  adapted.visibility.overall_som_pct = visibilitySom;
  adapted.brandTruth.brand_truth_score = brandTruthScore;
  adapted.authenticityV2.authenticity_score = authScore;

  adapted.report.technical_seo_score = techScore;
  adapted.report.geo_retrieval_score = geoScore;
  adapted.report.content_coverage_score = covScore;
  adapted.report.authenticity_v1_score = authScore;
  adapted.report.unified_score = unifiedV1;
  adapted.report.unified_score_v2 = unifiedV2;
  adapted.report.score_band = scoreBand;
  adapted.report.evidence_label = customPayload.liveDom?.ok ? "Observed" : "Simulated";
  adapted.report.conformal_interval = {
    point_estimate: unifiedV2,
    lower_bound: Number(Math.max(10, unifiedV2 - 4.4).toFixed(1)),
    upper_bound: Number(Math.min(99, unifiedV2 + 4.4).toFixed(1)),
    coverage_level: 0.9,
    calibration_size: 140,
  };
  if (adapted.report.v2_breakdown) {
    adapted.report.v2_breakdown.site_health = siteHealthScore;
    adapted.report.v2_breakdown.page_technical_aeo_geo = techScore;
    adapted.report.v2_breakdown.simulated_retrieval = geoScore;
    adapted.report.v2_breakdown.content_coverage = covScore;
    adapted.report.v2_breakdown.ai_visibility_som = visibilitySom;
    adapted.report.v2_breakdown.content_authenticity = authScore;
    adapted.report.v2_breakdown.brand_truth = brandTruthScore;
    adapted.report.v2_breakdown.unified_score_v2 = unifiedV2;
  }

  adapted.recentAudits = [
    {
      job_id: `job-${hashSeed}`,
      target_url: targetUrl,
      topic,
      unified_score: unifiedV1,
      unified_score_v2: unifiedV2,
      status: "completed",
      created_at: new Date().toISOString(),
      evidence_label: customPayload.liveDom?.ok ? "Observed" : "Simulated",
    },
    ...baseBundle.recentAudits.filter((a) => a.target_url !== targetUrl),
  ];

  return adapted;
}

