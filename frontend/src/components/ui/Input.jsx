/**
 * Input — Form text input with optional icon, hint, error
 */
import React from 'react';
import styles from './Input.module.css';

export default function Input({
  label,
  hint,
  error,
  icon: Icon,
  className = '',
  id,
  ...rest
}) {
  const inputId = id || (label ? `input-${label.toLowerCase().replace(/\s+/g, '-')}` : undefined);

  return (
    <div className={`${styles.inputWrap} ${className}`}>
      {label && (
        <label htmlFor={inputId} className={styles.label}>
          {label}
        </label>
      )}
      <div className={styles.controlContainer}>
        {Icon && (
          <span className={styles.iconSlot}>
            <Icon size={16} />
          </span>
        )}
        <input
          id={inputId}
          className={`${styles.control} ${Icon ? styles.withIcon : ''} ${error ? styles.hasError : ''}`}
          aria-invalid={error ? 'true' : undefined}
          aria-describedby={error ? `${inputId}-error` : hint ? `${inputId}-hint` : undefined}
          {...rest}
        />
      </div>
      {hint && !error && (
        <span id={`${inputId}-hint`} className={styles.hint}>{hint}</span>
      )}
      {error && (
        <span id={`${inputId}-error`} className={styles.errorMsg} role="alert">{error}</span>
      )}
    </div>
  );
}

