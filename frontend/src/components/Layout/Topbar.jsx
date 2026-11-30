/**
 * Topbar — 56px top bar with breadcrumb, active target chip, mock toggle, lang/theme toggles, extension trigger
 * Preserves: data-testid="mock-mode-toggle", data-testid="chrome-extension-trigger"
 */
import React, { useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { Sun, Moon, ChevronRight, MessageSquare } from 'lucide-react';
import { PAGE_ROUTES } from '../../mock/mockDataStore.js';
import { useAudit } from '../../hooks/useAudit.js';
import { toggleTheme } from '../../utils/theme.js';
import { EvidenceBadge } from '../ui/index.js';
import { NAV_GROUPS, PAGE_LABELS } from './Sidebar.jsx';
import styles from './Topbar.module.css';

const LANGUAGES = [
  { code: 'en', label: 'EN' },
  { code: 'ur', label: 'اردو' },
  { code: 'roman_ur', label: 'Roman UR' },
];

export default function Topbar({ onOpenExtension, extVerified = false }) {
  const { mockMode, setMockMode, language, setLanguage, bundle } = useAudit();
  const location = useLocation();
  const [isDark, setIsDark] = useState(
    () => document.documentElement.getAttribute('data-theme') === 'dark'
  );

  const report = bundle?.report;
  const currentTargetUrl = report?.target_url || 'https://bugslayers.ai/docs/hybrid-rag-seo';
  const unifiedV2 = report?.unified_score_v2 ?? 79.4;

  const activeRoute =
    PAGE_ROUTES.find((r) =>
      r.path === '/' ? location.pathname === '/' : location.pathname.startsWith(r.path)
    ) || PAGE_ROUTES[0];

  const activeGroup = NAV_GROUPS.find((g) => g.pageIds.includes(activeRoute.id));
  const pageLabel = PAGE_LABELS[activeRoute.id] || activeRoute.label;

  const handleThemeToggle = () => {
    const next = toggleTheme();
    setIsDark(next === 'dark');
  };

  return (
    <header className={styles.topbar}>
      {/* Left: Breadcrumb + Active Target & Score */}
      <div className={styles.leftSection}>
        <nav className={styles.breadcrumb} aria-label="Breadcrumb">
          {activeGroup && (
            <>
              <span className={styles.breadcrumbLink}>{activeGroup.label}</span>
              <ChevronRight size={14} className={styles.breadcrumbSep} />
            </>
          )}
          <span className={styles.breadcrumbCurrent}>{pageLabel}</span>
        </nav>

        <div className={styles.auditChip} title={`Target: ${currentTargetUrl}`}>
          <span className={styles.auditUrl} data-ltr>
            {currentTargetUrl.replace(/^https?:\/\//, '')}
          </span>
          <span>·</span>
          <span className={styles.scoreBadge}>Score: {unifiedV2}</span>
        </div>

        <EvidenceBadge
          label={report?.evidence_label || (mockMode ? 'Simulated' : 'Observed')}
        />
      </div>

      {/* Right Controls */}
      <div className={styles.controls}>
        {/* Language & RTL Switcher */}
        <div className={styles.langGroup} role="group" aria-label="Language and RTL Selector">
          {LANGUAGES.map((lang) => (
            <button
              key={lang.code}
              type="button"
              className={`${styles.langOption} ${language === lang.code ? styles.langOptionActive : ''}`}
              onClick={() => setLanguage(lang.code)}
            >
              {lang.label}
            </button>
          ))}
        </div>

        {/* MNZ Chrome Extension Inspector Trigger */}
        <button
          type="button"
          className={`${styles.extBtn} ${extVerified ? styles.extBtnVerified : ''}`}
          onClick={onOpenExtension}
          data-testid="chrome-extension-trigger"
          title="MNZ Chrome Extension — Live HTML/DOM Inspector & Score Calculator"
        >
          <img src="/mnz-icon.png" alt="MNZ Extension" className={styles.extIcon} />
          <span>{extVerified ? `Verified (${unifiedV2})` : 'Extension'}</span>
        </button>

        {/* Mock / Live Mode Toggle */}
        <button
          type="button"
          className={`${styles.statusChip} ${mockMode ? styles.statusMock : styles.statusLive}`}
          onClick={() => setMockMode((prev) => !prev)}
          data-testid="mock-mode-toggle"
          title={mockMode ? 'Mock data mode active — click for live API' : 'Live API mode active — click for mock'}
        >
          <span className={styles.statusDot} />
          {mockMode ? 'Mock mode' : 'Live API'}
        </button>

        {/* Theme Toggle */}
        <button
          type="button"
          className={styles.controlBtn}
          onClick={handleThemeToggle}
          aria-label={isDark ? 'Switch to light theme' : 'Switch to dark theme'}
          title={isDark ? 'Switch to light theme' : 'Switch to dark theme'}
        >
          {isDark ? <Sun size={15} /> : <Moon size={15} />}
        </button>

        {/* Copilot Quick Link */}
        <Link to="/seo-copilot" className={styles.copilotLink}>
          <MessageSquare size={14} />
          <span>Copilot</span>
        </Link>
      </div>
    </header>
  );
}
