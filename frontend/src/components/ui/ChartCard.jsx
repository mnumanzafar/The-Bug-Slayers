/**
 * ChartCard — Card wrapper for Recharts charts
 */
import React from 'react';
import styles from './ChartCard.module.css';

export default function ChartCard({
  title,
  description,
  badge,
  toolbar,
  children,
  className = '',
}) {
  return (
    <div className={`${styles.root} ${className}`}>
      {(title || toolbar) && (
        <div className={styles.header}>
          <div className={styles.headerLeft}>
            {title && <h4 className={styles.title}>{title}</h4>}
            {description && <p className={styles.description}>{description}</p>}
          </div>
          <div className={styles.toolbar}>
            {badge}
            {toolbar}
          </div>
        </div>
      )}
      <div className={styles.body}>{children}</div>
    </div>
  );
}

