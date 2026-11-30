/**
 * Tabs — Horizontal tab bar
 * Preserves data-testid pattern: {prefix}-tab-{id}
 */
import React from 'react';
import styles from './Tabs.module.css';

export default function Tabs({
  tabs = [],
  activeId,
  onChange,
  testIdPrefix = '',
  className = '',
}) {
  return (
    <div className={`${styles.root} ${className}`} role="tablist">
      {tabs.map((tab) => {
        const isActive = tab.id === activeId;
        const Icon = tab.icon;
        const testId = testIdPrefix ? `${testIdPrefix}-tab-${tab.id}` : undefined;

        return (
          <button
            key={tab.id}
            role="tab"
            aria-selected={isActive}
            className={`${styles.tab} ${isActive ? styles.active : ''}`}
            onClick={() => onChange?.(tab.id)}
            data-testid={testId}
          >
            {Icon && <Icon size={14} />}
            {tab.label}
            {tab.badge != null && (
              <span className={styles.tabBadge}>{tab.badge}</span>
            )}
          </button>
        );
      })}
    </div>
  );
}

