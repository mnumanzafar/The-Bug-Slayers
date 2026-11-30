/**
 * Page 11: Competitive Comparison (`frontend/src/pages/CompetitiveComparison.jsx`)
 * Preserves: data-testid="page-11-competitive-comparison"
 */

import React from 'react';
import { useAudit } from '../hooks/useAudit.js';
import CompetitiveCard from '../components/CompetitiveCard.jsx';
import { PageHeader, EvidenceBadge } from '../components/ui/index.js';

export default function CompetitiveComparison() {
  const { bundle } = useAudit();
  const competitive = bundle?.competitive || {};

  return (
    <div data-testid="page-11-competitive-comparison">
      <PageHeader
        title="Compare sites"
        description="Direct metric-by-metric comparison between your target page and the top-scoring reference competitor."
        badge={<EvidenceBadge label={competitive.evidence_label || 'Simulated'} />}
      />

      <CompetitiveCard comparison={competitive} />
    </div>
  );
}
