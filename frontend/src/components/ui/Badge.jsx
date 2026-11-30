/**
 * Badge — Generic status pill
 */
import React from 'react';
import styles from './Badge.module.css';

export default function Badge({
  variant = 'default',
  size = 'md',
  icon: Icon,
  children,
  className = '',
  ...rest
}) {
  const classes = [
    styles.root,
    styles[variant],
    styles[size],
    className,
  ].filter(Boolean).join(' ');

  return (
    <span className={classes} {...rest}>
      {Icon && <Icon size={size === 'sm' ? 10 : 12} />}
      {children}
    </span>
  );
}

