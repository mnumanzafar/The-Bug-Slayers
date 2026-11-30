/**
 * Page 1: Input & Configuration (`frontend/src/pages/InputPage.jsx`)
 * Redesigned with token-based UI primitives.
 * Preserves: data-testid="page-1-input", data-testid="start-audit-btn"
 */

import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { CheckCircle2, AlertCircle, Plus, X, Settings, Play } from 'lucide-react';
import { validateAuditUrlClient } from '../api/client.js';
import { useAudit } from '../hooks/useAudit.js';
import {
  PageHeader,
  Card,
  Input,
  Select,
  Button,
  Banner,
  EvidenceBadge,
} from '../components/ui/index.js';
import styles from './InputPage.module.css';

const RETRIEVAL_OPTIONS = [
  { value: 'hybrid', label: 'Hybrid RRF (k=60, BM25 + Dense)' },
  { value: 'jev_hybrid', label: 'Tri-Modal Hybrid (BM25 + Dense + MaxSim)' },
  { value: 'bm25', label: 'BM25 Lexical Only' },
  { value: 'dense', label: 'Dense Vector Only (BGE-small 384d)' },
];

const LLM_PROVIDER_OPTIONS = [
  { value: 'none', label: 'None (100% Deterministic Fallback)' },
  { value: 'ollama', label: 'Ollama Local (qwen2.5:3b / llama3.2)' },
  { value: 'gemini', label: 'Google Gemini API (BYOK)' },
  { value: 'openai', label: 'OpenAI API (BYOK)' },
  { value: 'perplexity', label: 'Perplexity Sonar API (BYOK)' },
  { value: 'anthropic', label: 'Anthropic Claude API (BYOK)' },
];

export default function InputPage() {
  const navigate = useNavigate();
  const { startNewAudit, loading, error, language, setLanguage } = useAudit();

  const [targetUrl, setTargetUrl] = useState('https://bugslayers.ai/docs/hybrid-rag-seo');
  const [topic, setTopic] = useState('Hybrid RAG & Generative Engine Optimization');
  const [competitorUrls, setCompetitorUrls] = useState([
    'https://competitor-a.com/rag-guide',
    'https://aiseo-labs.io/geo-playbook',
  ]);
  const [newCompUrl, setNewCompUrl] = useState('');
  const [showAdvanced, setShowAdvanced] = useState(true);

  // Advanced Config
  const [retrievalMethod, setRetrievalMethod] = useState('hybrid');
  const [simulationRuns, setSimulationRuns] = useState(10);
  const [topK, setTopK] = useState(5);
  const [chunkSize, setChunkSize] = useState(300);
  const [coverageThreshold, setCoverageThreshold] = useState(0.65);
  const [llmProvider, setLlmProvider] = useState('none');

  // Intelligence Toggles
  const [discoverCompetitors, setDiscoverCompetitors] = useState(true);
  const [siteCrawlEnabled, setSiteCrawlEnabled] = useState(true);
  const [siteCrawlCap] = useState(100);
  const [observedTracking, setObservedTracking] = useState(false);
  const [connectGsc, setConnectGsc] = useState(true);
  const [auditMobile, setAuditMobile] = useState(true);
  const [auditImages, setAuditImages] = useState(true);
  const [enableJev, setEnableJev] = useState(true);

  const urlValidation = validateAuditUrlClient(targetUrl);

  const handleAddCompetitor = () => {
    if (!newCompUrl.trim() || competitorUrls.length >= 10) return;
    const check = validateAuditUrlClient(newCompUrl.trim());
    if (!check.valid) return;
    setCompetitorUrls((prev) => [...prev, check.normalizedUrl]);
    setNewCompUrl('');
  };

  const handleRemoveCompetitor = (idx) => {
    setCompetitorUrls((prev) => prev.filter((_, i) => i !== idx));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!urlValidation.valid) return;

    await startNewAudit({
      target_url: urlValidation.normalizedUrl,
      topic: topic.trim() || 'Technical SEO & GEO Audit',
      reference_urls: competitorUrls,
      config: {
        retrieval_method: retrievalMethod,
        simulation_runs: Number(simulationRuns),
        top_k: Number(topK),
        chunk_size_words: Number(chunkSize),
        coverage_threshold: Number(coverageThreshold),
        llm_provider: llmProvider,
        language,
        enable_jev: enableJev,
        discover_competitors: discoverCompetitors,
        run_site_crawl: siteCrawlEnabled,
        max_site_crawl_pages: Number(siteCrawlCap),
        run_observed_visibility: observedTracking,
        run_mobile_audit: auditMobile,
        run_image_audit: auditImages,
      },
    });
    navigate('/crawl-status');
  };

  return (
    <div data-testid="page-1-input">
      <PageHeader
        title="New audit"
        description="Configure target URL, primary search topic, reference competitors, and audit analysis modules. Protected by real-time SSRF DNS/IP validation."
        badge={<EvidenceBadge label="Rule" title="Input & SSRF Security Validation" />}
      />

      <Card padding="lg">
        <form onSubmit={handleSubmit}>
          <div className={styles.formGrid2}>
            <div>
              <Input
                id="target-url-input"
                label="Target URL *"
                value={targetUrl}
                onChange={(e) => setTargetUrl(e.target.value)}
                placeholder="https://example.com/guide"
                required
                data-ltr
              />
              <div
                className={`${styles.validationMsg} ${
                  urlValidation.valid ? styles.validationValid : styles.validationInvalid
                }`}
              >
                {urlValidation.valid ? (
                  <>
                    <CheckCircle2 size={14} />
                    <span>Valid public HTTPS URL · SSRF guard passed</span>
                  </>
                ) : (
                  <>
                    <AlertCircle size={14} />
                    <span>{urlValidation.reason}</span>
                  </>
                )}
              </div>
            </div>

            <div>
              <Input
                id="topic-input"
                label="Primary topic / search intent *"
                value={topic}
                onChange={(e) => setTopic(e.target.value)}
                placeholder="e.g., Hybrid RAG & Generative Engine Optimization"
                hint="Used for sub-question decomposition and multi-engine prompt universe generation."
                required
              />
            </div>
          </div>

          {/* Competitor URLs */}
          <div className={styles.compSection}>
            <label className={styles.compLabel}>
              Reference competitor URLs ({competitorUrls.length}/10 — optional)
            </label>
            <div className={styles.compInputRow}>
              <div className={styles.compInputWrap}>
                <Input
                  value={newCompUrl}
                  onChange={(e) => setNewCompUrl(e.target.value)}
                  placeholder="https://competitor.com/guide"
                  data-ltr
                />
              </div>
              <Button
                type="button"
                variant="secondary"
                icon={Plus}
                onClick={handleAddCompetitor}
                disabled={competitorUrls.length >= 10}
              >
                Add URL
              </Button>
            </div>
            <div className={styles.compChips}>
              {competitorUrls.map((u, idx) => (
                <span key={u} className={styles.compChip} data-ltr>
                  {u}
                  <button
                    type="button"
                    className={styles.compRemoveBtn}
                    onClick={() => handleRemoveCompetitor(idx)}
                    aria-label={`Remove ${u}`}
                  >
                    <X size={13} />
                  </button>
                </span>
              ))}
            </div>
          </div>

          {/* Collapsible Advanced Configuration */}
          <div className={styles.advancedSection}>
            <div className={styles.toggleRow}>
              <Button
                type="button"
                variant="secondary"
                size="sm"
                icon={Settings}
                onClick={() => setShowAdvanced((prev) => !prev)}
              >
                {showAdvanced ? 'Hide' : 'Show'} advanced configuration &amp; module controls
              </Button>
            </div>

            {showAdvanced && (
              <div className={styles.advancedCard}>
                <div className={styles.grid3}>
                  <Select
                    label="Retrieval method"
                    value={retrievalMethod}
                    onChange={(e) => setRetrievalMethod(e.target.value)}
                    options={RETRIEVAL_OPTIONS}
                  />

                  <Input
                    type="number"
                    label="Stochastic simulation runs (N)"
                    min={5}
                    max={25}
                    value={simulationRuns}
                    onChange={(e) => setSimulationRuns(e.target.value)}
                  />

                  <Input
                    type="number"
                    label="Top-K retrieved chunks"
                    min={1}
                    max={20}
                    value={topK}
                    onChange={(e) => setTopK(e.target.value)}
                  />

                  <Input
                    type="number"
                    label="Target chunk size (words)"
                    min={100}
                    max={600}
                    value={chunkSize}
                    onChange={(e) => setChunkSize(e.target.value)}
                  />

                  <Input
                    type="number"
                    step="0.05"
                    min={0.4}
                    max={0.85}
                    label="Coverage threshold (τ)"
                    value={coverageThreshold}
                    onChange={(e) => setCoverageThreshold(e.target.value)}
                  />

                  <Select
                    label="LLM provider (optional BYOK / local)"
                    value={llmProvider}
                    onChange={(e) => setLlmProvider(e.target.value)}
                    options={LLM_PROVIDER_OPTIONS}
                  />
                </div>

                <div className={styles.subHeading}>Intelligence modules &amp; multilingual controls</div>
                <div className={styles.checkboxGrid}>
                  <label className={styles.checkboxLabel}>
                    <input
                      type="checkbox"
                      checked={discoverCompetitors}
                      onChange={(e) => setDiscoverCompetitors(e.target.checked)}
                    />
                    <span>Auto-discover competitors</span>
                  </label>

                  <label className={styles.checkboxLabel}>
                    <input
                      type="checkbox"
                      checked={siteCrawlEnabled}
                      onChange={(e) => setSiteCrawlEnabled(e.target.checked)}
                    />
                    <span>Site crawl ≤ {siteCrawlCap} pages (20-point check)</span>
                  </label>

                  <label className={styles.checkboxLabel}>
                    <input
                      type="checkbox"
                      checked={enableJev}
                      onChange={(e) => setEnableJev(e.target.checked)}
                    />
                    <span>Enable 4-pillar RAG retrieval engine</span>
                  </label>

                  <label className={styles.checkboxLabel}>
                    <input
                      type="checkbox"
                      checked={observedTracking}
                      onChange={(e) => setObservedTracking(e.target.checked)}
                    />
                    <span>Observed multi-LLM visibility tracker</span>
                  </label>

                  <label className={styles.checkboxLabel}>
                    <input
                      type="checkbox"
                      checked={connectGsc}
                      onChange={(e) => setConnectGsc(e.target.checked)}
                    />
                    <span>Connect Google Search Console quick-wins</span>
                  </label>

                  <label className={styles.checkboxLabel}>
                    <input
                      type="checkbox"
                      checked={auditMobile && auditImages}
                      onChange={(e) => {
                        setAuditMobile(e.target.checked);
                        setAuditImages(e.target.checked);
                      }}
                    />
                    <span>Mobile viewport &amp; image intelligence audit</span>
                  </label>
                </div>

                <div className={styles.langRow}>
                  <span className={styles.langTitle}>Audit language:</span>
                  {[
                    { id: 'en', text: 'English (EN)' },
                    { id: 'ur', text: 'Arabic-script Urdu (اردو — RTL)' },
                    { id: 'roman_ur', text: 'Roman Urdu [Experimental]' },
                  ].map((opt) => (
                    <label key={opt.id} className={styles.radioLabel}>
                      <input
                        type="radio"
                        name="audit-lang"
                        checked={language === opt.id}
                        onChange={() => setLanguage(opt.id)}
                      />
                      <span>{opt.text}</span>
                    </label>
                  ))}
                </div>
              </div>
            )}
          </div>

          {error && (
            <div className={styles.errorSpacing}>
              <Banner variant="danger">{error}</Banner>
            </div>
          )}

          <div className={styles.submitRow}>
            <Button
              type="submit"
              variant="primary"
              icon={Play}
              loading={loading}
              disabled={!urlValidation.valid}
              data-testid="start-audit-btn"
            >
              {loading ? 'Starting audit pipeline...' : 'START FULL AUDIT'}
            </Button>
          </div>
        </form>
      </Card>
    </div>
  );
}
