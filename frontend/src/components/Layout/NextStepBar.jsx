/**
 * NextStepBar — User-friendly sequential page navigation (replaces ScreenSequencePager)
 * Zero developer labels ("Screen X of 21" removed).
 */
import React from 'react';
import { Link, useLocation } from 'react-router-dom';
import { ArrowLeft, ArrowRight, RotateCcw } from 'lucide-react';
import { PAGE_ROUTES } from '../../mock/mockDataStore.js';
import { PAGE_LABELS, NAV_GROUPS } from './Sidebar.jsx';
import styles from './NextStepBar.module.css';

export default function NextStepBar() {
  const location = useLocation();
  const currentIndex = PAGE_ROUTES.findIndex((r) =>
    r.path === '/' ? location.pathname === '/' : location.pathname.startsWith(r.path)
  );
  const safeIndex = currentIndex >= 0 ? currentIndex : 0;
  const currentRoute = PAGE_ROUTES[safeIndex];
  const prevRoute = safeIndex > 0 ? PAGE_ROUTES[safeIndex - 1] : null;
  const nextRoute = safeIndex < PAGE_ROUTES.length - 1 ? PAGE_ROUTES[safeIndex + 1] : null;

  const currentLabel = PAGE_LABELS[currentRoute.id] || currentRoute.label;
  const currentGroup = NAV_GROUPS.find((g) => g.pageIds.includes(currentRoute.id));

  return (
    <nav className={styles.root} aria-label="Page sequence navigation">
      <div className={styles.navGroup}>
        {prevRoute ? (
          <Link to={prevRoute.path} className={`${styles.navLink} ${styles.secondaryLink}`}>
            <ArrowLeft size={15} />
            <span>Previous: {PAGE_LABELS[prevRoute.id] || prevRoute.label}</span>
          </Link>
        ) : (
          <span className={styles.mutedHint}>Start of audit workflow</span>
        )}
      </div>

      <div className={styles.centerInfo}>
        {currentGroup ? `${currentGroup.label} · ` : ''}
        <span className={styles.currentTitle}>{currentLabel}</span>
      </div>

      <div className={styles.navGroup}>
        {nextRoute ? (
          <Link to={nextRoute.path} className={`${styles.navLink} ${styles.primaryLink}`}>
            <span>Next: {PAGE_LABELS[nextRoute.id] || nextRoute.label}</span>
            <ArrowRight size={15} />
          </Link>
        ) : (
          <Link to="/" className={`${styles.navLink} ${styles.secondaryLink}`}>
            <RotateCcw size={15} />
            <span>Return to New audit</span>
          </Link>
        )}
      </div>
    </nav>
  );
}

