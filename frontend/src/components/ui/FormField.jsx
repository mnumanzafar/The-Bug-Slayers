/**
 * FormField — Wrapper: label + hint + children (input/select) + error
 */
import React from 'react';
import styles from './FormField.module.css';

export default function FormField({
  label,
  htmlFor,
  hint,
  error,
  required = false,
  children,
  className = '',
}) {
  return (
    <div className={`${styles.root} ${className}`}>
      {label && (
        <label htmlFor={htmlFor} className={styles.label}>
          {label}
          {required && <span className={styles.required}>*</span>}
        </label>
      )}
      {hint && !error && <span className={styles.hint}>{hint}</span>}
      {children}
      {error && <span className={styles.error} role="alert">{error}</span>}
    </div>
  );
}

