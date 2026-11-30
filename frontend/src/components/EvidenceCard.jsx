/**
 * RAG Evidence Card Component (`frontend/src/components/EvidenceCard.jsx`)
 * Preserves: data-testid="evidence-card", data-testid="jev-subspan"
 */

import React from 'react';
import { Card, Badge, EvidenceBadge } from './ui/index.js';
import styles from './EvidenceCard.module.css';

export function renderPassageWithSubspanHighlight(
  passageText = '',
  startChar = 0,
  endChar = 0,
  fallbackSpan = ''
) {
  const text = String(passageText || '');
  if (
    typeof startChar === 'number' &&
    typeof endChar === 'number' &&
    endChar > startChar &&
    startChar >= 0 &&
    endChar <= text.length
  ) {
    return (
      <>
        {text.slice(0, startChar)}
        <mark className={styles.subspanMark} data-testid="jev-subspan">
          {text.slice(startChar, endChar)}
        </mark>
        {text.slice(endChar)}
      </>
    );
  }
  if (fallbackSpan && text.includes(fallbackSpan)) {
    const idx = text.indexOf(fallbackSpan);
    return (
      <>
        {text.slice(0, idx)}
        <mark className={styles.subspanMark} data-testid="jev-subspan">
          {fallbackSpan}
        </mark>
        {text.slice(idx + fallbackSpan.length)}
      </>
    );
  }
  return text;
}

export default function EvidenceCard({ card }) {
  if (!card) return null;
  const isGold = Boolean(card.is_gold_opportunity || card.gap_type === 'Gold');

  return (
    <Card
      className={`${styles.cardSpacing} ${isGold ? styles.goldBorder : ''}`}
      data-testid="evidence-card"
    >
      <div className={styles.headerRow}>
        <div className={styles.titleGroup}>
          <Badge variant={isGold ? 'warning' : 'info'}>
            {isGold ? 'Gold opportunity (no competitor covers this)' : card.gap_type}
          </Badge>
          <h3 className={styles.title}>{card.sub_question_text}</h3>
        </div>
        <EvidenceBadge label={card.evidence_label || 'Simulated'} />
      </div>

      <p className={styles.summary}>{card.recommendation_summary}</p>

      {Array.isArray(card.passages) && card.passages.length > 0 && (
        <div className={styles.passageList}>
          {card.passages.map((p) => (
            <div key={p.passage_id} className={styles.passageCard}>
              <div className={styles.passageHeader}>
                <div>
                  <span className={styles.passageTitle}>{p.page_title}</span> ·{' '}
                  <span className={styles.passagePath}>{p.heading_path}</span>
                </div>
                <div className={styles.passageMetrics} data-ltr>
                  <span className={styles.simScore}>
                    Similarity: {Number(p.similarity_score).toFixed(2)}
                  </span>
                  <span className={styles.faithScore}>
                    Faithfulness: {Number(p.faithfulness_score).toFixed(2)}
                  </span>
                </div>
              </div>
              <blockquote className={styles.blockquote}>
                &ldquo;
                {renderPassageWithSubspanHighlight(
                  p.passage_text,
                  p.span_start_char,
                  p.span_end_char,
                  p.best_matching_span
                )}
                &rdquo;
              </blockquote>
              <div className={styles.sourceLine} data-ltr>
                Source: {p.source_url}
              </div>
            </div>
          ))}
        </div>
      )}

      {Array.isArray(card.suggested_outline) && card.suggested_outline.length > 0 && (
        <div className={styles.outlineBox}>
          <div className={styles.outlineTitle}>Suggested grounded section outline</div>
          <ul className={styles.outlineList}>
            {card.suggested_outline.map((line, i) => (
              <li key={i}>{line}</li>
            ))}
          </ul>
        </div>
      )}
    </Card>
  );
}
