/**
 * EvidenceBadge — Evidence-type chip with lucide icon
 * Types: Observed, Simulated, Rule, Model estimate, Experimental
 * Preserves data-testid="evidence-badge"
 */
import React from 'react';
import { Eye, FlaskConical, Ruler, BrainCircuit, Beaker } from 'lucide-react';
import styles from './EvidenceBadge.module.css';

const EVIDENCE_MAP = {
  observed:      { icon: Eye,           style: styles.observed,     display: 'Observed' },
  simulated:     { icon: FlaskConical,  style: styles.simulated,    display: 'Simulated' },
  rule:          { icon: Ruler,         style: styles.rule,         display: 'Rule' },
  'model estimate': { icon: BrainCircuit, style: styles.model,     display: 'Model estimate' },
  model_estimate:   { icon: BrainCircuit, style: styles.model,     display: 'Model estimate' },
  experimental:  { icon: Beaker,        style: styles.experimental, display: 'Experimental' },
};

export default function EvidenceBadge({ label = 'Simulated', title }) {
  const key = String(label || 'Simulated').trim().toLowerCase();
  const config = EVIDENCE_MAP[key] || EVIDENCE_MAP.simulated;
  const IconComp = config.icon;

  return (
    <span
      className={`${styles.root} ${config.style}`}
      title={title || `Evidence: ${config.display}`}
      data-testid="evidence-badge"
    >
      <IconComp size={12} />
      {config.display}
    </span>
  );
}

