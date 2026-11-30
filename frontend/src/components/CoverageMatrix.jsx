/**
 * Sub-Question x Page Semantic Coverage Matrix Heatmap (`frontend/src/components/CoverageMatrix.jsx`)
 */

import React from 'react';
import { CheckCircle2, AlertTriangle, XCircle } from 'lucide-react';
import { Card, EvidenceBadge } from './ui/index.js';
import styles from './CoverageMatrix.module.css';

function getCellMeta(level) {
  if (level === 'covered') return { cls: styles.covered, Icon: CheckCircle2 };
  if (level === 'partial') return { cls: styles.partial, Icon: AlertTriangle };
  return { cls: styles.uncovered, Icon: XCircle };
}

export default function CoverageMatrix({
  subQuestions = [],
  matrixCells = [],
  evidenceLabel = 'Simulated',
}) {
  const pagesMap = new Map();
  matrixCells.forEach((cell) => {
    if (!pagesMap.has(cell.page_url)) {
      pagesMap.set(cell.page_url, { url: cell.page_url, isTarget: cell.is_target });
    }
  });
  const pages = Array.from(pagesMap.values());

  return (
    <Card>
      <div className={styles.headerRow}>
        <div>
          <h3 className={styles.title}>Sub-question × page semantic coverage heatmap</h3>
          <div className={styles.subtitle}>
            Thresholds: Covered ≥ 0.65 · Partial 0.40–0.64 · Uncovered &lt; 0.40
          </div>
        </div>
        <EvidenceBadge label={evidenceLabel} />
      </div>

      <div className={styles.tableWrap}>
        <table className={styles.table}>
          <thead>
            <tr>
              <th className={`${styles.th} ${styles.thQuestion}`}>
                Decomposed sub-question (intent &amp; weight)
              </th>
              {pages.map((p) => (
                <th key={p.url} className={styles.th}>
                  <div>{p.isTarget ? 'Your page' : 'Competitor'}</div>
                  <div className={styles.thUrl} data-ltr>
                    {p.url.replace(/^https?:\/\//, '')}
                  </div>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {subQuestions.map((sq) => (
              <tr key={sq.question_id} className={styles.tr}>
                <td className={styles.td}>
                  <div className={styles.questionText}>{sq.text}</div>
                  <div className={styles.questionMeta}>
                    Intent: <span className={styles.intentText}>{sq.intent}</span> · Importance:{' '}
                    <strong>{sq.importance_weight}x</strong>
                  </div>
                </td>
                {pages.map((p) => {
                  const cell = matrixCells.find(
                    (c) => c.sub_question_id === sq.question_id && c.page_url === p.url
                  );
                  if (!cell) {
                    return (
                      <td key={p.url} className={styles.td}>
                        —
                      </td>
                    );
                  }
                  const { cls, Icon } = getCellMeta(cell.coverage_level);
                  return (
                    <td key={p.url} className={styles.td}>
                      <span className={`${styles.cellPill} ${cls}`} data-ltr>
                        <Icon size={13} />
                        {Number(cell.similarity_score).toFixed(2)}
                      </span>
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Card>
  );
}
