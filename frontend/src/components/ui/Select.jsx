/**
 * Select — Native dropdown with consistent styling
 */
import React from 'react';
import { ChevronDown } from 'lucide-react';
import styles from './Input.module.css';

export default function Select({
  label,
  hint,
  error,
  options = [],
  placeholder,
  className = '',
  id,
  ...rest
}) {
  const selectId = id || (label ? `select-${label.toLowerCase().replace(/\s+/g, '-')}` : undefined);

  return (
    <div className={`${styles.inputWrap} ${className}`}>
      {label && (
        <label htmlFor={selectId} className={styles.label}>
          {label}
        </label>
      )}
      <div className={styles.controlContainer}>
        <select
          id={selectId}
          className={`${styles.select} ${error ? styles.hasError : ''}`}
          aria-invalid={error ? 'true' : undefined}
          {...rest}
        >
          {placeholder && (
            <option value="" disabled>
              {placeholder}
            </option>
          )}
          {options.map((opt) => {
            const value = typeof opt === 'string' ? opt : opt.value;
            const text = typeof opt === 'string' ? opt : opt.label;
            return (
              <option key={value} value={value}>
                {text}
              </option>
            );
          })}
        </select>
        <span className={styles.selectChevron}>
          <ChevronDown size={16} />
        </span>
      </div>
      {hint && !error && (
        <span className={styles.hint}>{hint}</span>
      )}
      {error && (
        <span className={styles.errorMsg} role="alert">{error}</span>
      )}
    </div>
  );
}

