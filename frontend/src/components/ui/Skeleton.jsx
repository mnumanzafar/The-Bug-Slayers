/**
 * Skeleton — CSS-only shimmer loading placeholder
 */
import React from 'react';
import styles from './Skeleton.module.css';

export default function Skeleton({
  variant = 'text',
  width,
  height,
  lines = 1,
  className = '',
}) {
  const variantClass = styles[variant] || styles.text;

  if (variant === 'text' && lines > 1) {
    return (
      <div className={className}>
        {Array.from({ length: lines }, (_, i) => (
          <div
            key={i}
            className={`${styles.root} ${variantClass}`}
            style={width || height ? { width, height } : undefined}
          />
        ))}
      </div>
    );
  }

  return (
    <div
      className={`${styles.root} ${variantClass} ${className}`}
      style={{ width, height }}
    />
  );
}

