/**
 * Button — Foundation UI primitive
 */
import React from 'react';
import { Loader2 } from 'lucide-react';
import styles from './Button.module.css';

export default function Button({
  variant = 'primary',
  size = 'md',
  icon: Icon,
  iconPosition = 'start',
  loading = false,
  disabled = false,
  fullWidth = false,
  children,
  className = '',
  ...rest
}) {
  const classes = [
    styles.root,
    styles[variant],
    styles[size],
    fullWidth ? styles.fullWidth : '',
    className,
  ].filter(Boolean).join(' ');

  const isDisabled = disabled || loading;

  return (
    <button className={classes} disabled={isDisabled} {...rest}>
      {loading && <Loader2 size={size === 'sm' ? 14 : 16} className={styles.spinner} />}
      {!loading && Icon && iconPosition === 'start' && <Icon size={size === 'sm' ? 14 : 16} />}
      {children && <span>{children}</span>}
      {!loading && Icon && iconPosition === 'end' && <Icon size={size === 'sm' ? 14 : 16} />}
    </button>
  );
}

