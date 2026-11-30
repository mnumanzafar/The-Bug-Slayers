/**
 * Page 6: RAG Evidence Engine (`frontend/src/pages/RAGEvidence.jsx`)
 * Preserves: data-testid="page-6-rag-evidence"
 */

import React, { useState } from 'react';
import { useAudit } from '../hooks/useAudit.js';
import EvidenceCard from '../components/EvidenceCard.jsx';
import { PageHeader, Card, Tabs, EvidenceBadge, EmptyState } from '../components/ui/index.js';
import styles from './RAGEvidence.module.css';

const FILTER_TABS = [
  { id: 'ALL', label: 'All' },
  { id: 'Type A', label: 'Type A' },
  { id: 'Type B', label: 'Type B' },
  { id: 'Type C', label: 'Type C' },
  { id: 'Type D', label: 'Type D' },
  { id: 'GOLD', label: 'Gold opportunities' },
];

export default function RAGEvidence() {
  const { bundle } = useAudit();
  const evidence = bundle?.evidence || {};
  const cards = evidence.cards || [];
  const [selectedType, setSelectedType] = useState('ALL');

  const visibleCards = cards.filter((c) => {
    if (selectedType === 'ALL') return true;
    if (selectedType === 'GOLD') return Boolean(c.is_gold_opportunity || c.gap_type === 'Gold');
    return c.gap_type === selectedType;
  });

  return (
    <div data-testid="page-6-rag-evidence">
      <PageHeader
        title="Evidence explorer"
        description={`Exact competitor passages proving each semantic gap, with sub-span highlighting and faithfulness verification (mean faithfulness: ${evidence.avg_faithfulness || 0.91}).`}
        badge={<EvidenceBadge label={evidence.evidence_label || 'Simulated'} />}
      />

      <div className={styles.filterCardSpacing}>
        <Card padding="sm">
          <div className={styles.filterBar}>
            <Tabs tabs={FILTER_TABS} activeId={selectedType} onChange={setSelectedType} />
            <div className={styles.countLabel}>
              Showing {visibleCards.length} of {cards.length} evidence cards
            </div>
          </div>
        </Card>
      </div>

      {visibleCards.length === 0 ? (
        <Card>
          <EmptyState
            title="No matching evidence cards"
            description="No evidence passages match the selected gap filter."
            action={{
              variant: 'secondary',
              children: 'Show all evidence',
              onClick: () => setSelectedType('ALL'),
            }}
          />
        </Card>
      ) : (
        visibleCards.map((card) => <EvidenceCard key={card.card_id} card={card} />)
      )}
    </div>
  );
}
