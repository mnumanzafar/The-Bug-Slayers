/**
 * Application Footer (`frontend/src/components/Layout/Footer.jsx`)
 * Displays mandatory Score Transparency notice and Evidence-Label legend (V-58).
 */
import React from 'react';
import { EvidenceBadge } from '../ui/index.js';
import styles from './Footer.module.css';

export default function Footer() {
  return (
    <footer className={styles.footer}>
      <div className={styles.left}>
        <span className={styles.brandStrong}>The Bug Slayers</span>
        <span>— Led by Muhammad Noman Zafar with Iqra Shahzadi &amp; Humaira Sehar ·</span>
        <span className={styles.disclaimer}>
          All scores represent predicted AI retrieval &amp; citation readiness (never guaranteed search rankings).
        </span>
      </div>
      <div className={styles.legend}>
        <span className={styles.legendLabel}>Evidence types:</span>
        <EvidenceBadge label="Observed" />
        <EvidenceBadge label="Simulated" />
        <EvidenceBadge label="Rule" />
        <EvidenceBadge label="Model estimate" />
        <EvidenceBadge label="Experimental" />
      </div>
    </footer>
  );
}
