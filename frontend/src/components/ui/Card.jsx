/**
 * Card — Container surface with variant and padding
 */
import React from 'react';
import styles from './Card.module.css';

const PAD_MAP = { none: styles.padNone, sm: styles.padSm, md: styles.padMd, lg: styles.padLg };

export default function Card({
  variant = 'default',
  padding = 'md',
  children,
  className = '',
  ...rest
}) {
  const classes = [
    styles.root,
    styles[variant],
    PAD_MAP[padding] || PAD_MAP.md,
    className,
  ].filter(Boolean).join(' ');

  return (
    <div className={classes} {...rest}>
      {children}
    </div>
  );
}

