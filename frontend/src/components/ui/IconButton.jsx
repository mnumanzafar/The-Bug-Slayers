/**
 * IconButton — Square icon-only button with accessible label
 */
import React from 'react';
import styles from './Button.module.css';

export default function IconButton({
  icon: Icon,
  label,
  variant = 'ghost',
  size = 'md',
  className = '',
  ...rest
}) {
  if (!Icon) return null;

  const classes = [
    styles.root,
    styles[variant],
    styles[size],
    styles.iconOnly,
    className,
  ].filter(Boolean).join(' ');

  return (
    <button className={classes} aria-label={label} title={label} {...rest}>
      <Icon size={size === 'sm' ? 14 : 16} />
    </button>
  );
}

