/**
 * Page 8: Methodology & Transparency (`frontend/src/pages/Methodology.jsx`)
 * Preserves: data-testid="page-8-methodology"
 */

import React, { useState } from 'react';
import { Check, X } from 'lucide-react';
import {
  PageHeader,
  Card,
  DataTable,
  EvidenceBadge,
} from '../components/ui/index.js';
import styles from './Methodology.module.css';

const METHODOLOGY_SECTIONS = [
  {
    id: 'geo-score',
    title: '1. Rank-Weighted GEO Retrieval Score',
    badge: 'Simulated',
    formula:
      'GEO_Score = 100 × Σ(freq_c × w_c) / Σ(w_c), where w_c = 1 / avg_rank_c (never retrieved → K + 1)',
    description:
      'Sums over all target-page chunks across N=10 stochastic runs (isotropic Gaussian query perturbation σ=0.01 and 85% pool subsampling). Never-retrieved chunks receive the worst-rank penalty K + 1 so pages with many dead sections cannot inflate their score.',
  },
  {
    id: 'rrf-jev',
    title: '2. Hybrid RRF (k=60) & Joint Embedding Vector (JEV) 4-Pillar Engine',
    badge: 'Simulated',
    formula:
      'RRF(c) = 1/(60 + rank_BM25(c)) + 1/(60 + rank_Dense(c)) · v_JEV = L2Norm(0.15·v_title + 0.25·v_heading + 0.60·v_body)',
    description:
      'Pillar 1 fuses hierarchical context into a 384-dim vector; Pillar 2 combines Dense + BM25 + ColBERT late-interaction MaxSim; Pillar 3 indexes visual OCR chunks; Pillar 4 highlights the highest-similarity 40–60 word sub-span.',
  },
  {
    id: 'coverage-gaps',
    title: '3. Content Coverage Matrix & Gap Taxonomy (Type A, B, C, D, Gold)',
    badge: 'Simulated',
    formula: 'Coverage_Score = 100 × Σ(I_q × Score(q, Target)) / Σ(I_q)',
    description:
      'Type A (Missing < 0.40), Type B (Shallow 0.40–0.64), Type C (Unstructured: max < 0.65 ∧ mean Top-3 ≥ 0.52 with Type B precedence), Type D (Competitive deficit ≥ 0.20), and Gold Opportunity (neither target nor any competitor ≥ 0.50).',
  },
  {
    id: 'priority-formula',
    title: '4. Recommendation Priority Formula with Evidence Boost',
    badge: 'Rule',
    formula: 'Priority = S_gap × I_question × (0.5 + 0.5 · E_strength) / C_effort',
    description:
      'Uses the multiplier (0.5 + 0.5 · E_strength) ∈ [0.5, 1.0] so that Gold Opportunities (where competitor evidence E_strength = 0) retain 50% base priority weight instead of collapsing to zero.',
  },
  {
    id: 'unified-v2',
    title: '5. Unified Visibility Score Weight Renormalization',
    badge: 'Simulated',
    formula: 'Unified = Σ_{m ∈ Active} w_m · S_m / Σ_{m ∈ Active} w_m',
    description:
      'Combines SiteHealth (0.15), PageTech/AEO/GEO (0.15), SimulatedRetrieval (0.20), Coverage (0.20), Observed AI Visibility SoM (0.15), Authenticity (0.08), and BrandTruth (0.07). When no BYOK LLM key is configured, Observed SoM is skipped and remaining weights renormalize to 1.0.',
  },
  {
    id: 'visibility-wilson',
    title: '6. Share of Model (SoM), Citation Share (CS), PWV & Wilson 95% CIs',
    badge: 'Observed',
    formula:
      'SoM(b) = Mentions(b) / TotalResponses · PWV(b) = Avg((4 - min(pos,3))/3 · SentimentWeight)',
    description:
      'Multi-LLM visibility proportions are reported with non-asymptotic 95% Wilson score confidence intervals and split-half reliability across prompt clusters.',
  },
  {
    id: 'authenticity-conformal',
    title: '7. Information Gain, EWMA+PELT Drift & 90% Split-Conformal Calibration',
    badge: 'Model estimate',
    formula:
      'InfoGain(c) = 1 - max_{r ∈ Comp} cos(e_c, e_r) · Conformal Interval: [ŷ - q̂_{0.90}, ŷ + q̂_{0.90}]',
    description:
      'ML probabilities are calibrated via Isotonic Regression (ECE ≤ 0.05) and wrapped in distribution-free 90% split-conformal prediction intervals.',
  },
];

export default function Methodology() {
  const [spotChecks, setSpotChecks] = useState([
    {
      id: 1,
      question: 'How does Reciprocal Rank Fusion (RRF k=60) work?',
      chatgpt: true,
      perplexity: true,
      googleAio: true,
    },
    {
      id: 2,
      question: 'What are the 4 pillars of Joint Embedding Vectors (JEV)?',
      chatgpt: true,
      perplexity: true,
      googleAio: false,
    },
    {
      id: 3,
      question: 'How do Urdu queries behave under BGE-M3?',
      chatgpt: false,
      perplexity: false,
      googleAio: false,
    },
  ]);

  const toggleCell = (rowId, key) => {
    setSpotChecks((prev) =>
      prev.map((r) => (r.id === rowId ? { ...r, [key]: !r[key] } : r))
    );
  };

  const renderToggle = (cited, row, engine) => (
    <button
      type="button"
      onClick={() => toggleCell(row.id, engine)}
      className={`${styles.togglePill} ${cited ? styles.cited : styles.notCited}`}
    >
      {cited ? <Check size={12} /> : <X size={12} />}
      <span>{cited ? 'Cited' : 'Not cited'}</span>
    </button>
  );

  const spotColumns = [
    {
      key: 'question',
      header: 'Decomposed Sub-Question',
      render: (val) => <strong>{val}</strong>,
    },
    {
      key: 'chatgpt',
      header: 'ChatGPT Search',
      render: (val, row) => renderToggle(val, row, 'chatgpt'),
    },
    {
      key: 'perplexity',
      header: 'Perplexity AI',
      render: (val, row) => renderToggle(val, row, 'perplexity'),
    },
    {
      key: 'googleAio',
      header: 'Google AI Overview',
      render: (val, row) => renderToggle(val, row, 'googleAio'),
    },
  ];

  return (
    <div data-testid="page-8-methodology">
      <PageHeader
        title="Methodology"
        description="Zero-black-box transparency: exact mathematical equations, score interpretation bands, manual AI citation verification table, and known limitations."
        badge={<EvidenceBadge label="Rule" />}
      />

      <div className={styles.sectionStack}>
        {METHODOLOGY_SECTIONS.map((sec) => (
          <Card key={sec.id}>
            <div className={styles.cardHeader}>
              <h3 className={styles.cardTitle}>{sec.title}</h3>
              <EvidenceBadge label={sec.badge} />
            </div>
            <div className={styles.formulaBox} data-ltr>
              {sec.formula}
            </div>
            <p className={styles.cardDesc}>{sec.description}</p>
          </Card>
        ))}
      </div>

      <div className={styles.spotCheckWrap}>
        <Card>
          <h3 className={styles.cardTitle}>Interactive manual AI citation Spot-Check tracker</h3>
          <p className={styles.spotCheckDesc}>
            Click any cell below to record whether your target URL appears in live ChatGPT Search,
            Perplexity, or Google AI Overviews for your decomposed sub-questions.
          </p>
          <DataTable columns={spotColumns} rows={spotChecks} compact />
        </Card>
      </div>

      <Card variant="sunken">
        <div className={styles.limitationsTitle}>Known Limitations &amp; Epistemic Guardrails</div>
        <ul className={styles.limitationsList}>
          <li>
            <strong>Retrieval readiness vs. guaranteed ranking:</strong> Simulated GEO scores measure
            retrieval and extraction readiness (Spearman ρ = 0.52), not guaranteed search positions.
          </li>
          <li>
            <strong>LLM provider drift:</strong> Live AI engines update system prompts and retrieval
            indices continuously; observed Share of Model (SoM) is stamped with provider, model
            version, and date.
          </li>
          <li>
            <strong>Roman Urdu experimental status:</strong> Latin-script Roman Urdu lacks a
            standardized orthography and is evaluated separately with an explicit Experimental
            badge.
          </li>
        </ul>
      </Card>
    </div>
  );
}
