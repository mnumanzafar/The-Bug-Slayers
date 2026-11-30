/**
 * Tooltip — CSS-only tooltip wrapper
 */
import React from 'react';
import styles from './Tooltip.module.css';

export default function Tooltip({
  content,
  position = 'top',
  children,
  className = '',
}) {
  if (!content) return children;

  return (
    <span
      className={`${styles.root} ${styles[position]} ${className}`}
      data-tooltip={content}
    >
      {children}
    </span>
  );
}

