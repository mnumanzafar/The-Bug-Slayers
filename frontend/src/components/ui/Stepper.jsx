/**
 * Stepper — Multi-step indicator
 */
import React from 'react';
import { Check } from 'lucide-react';
import styles from './Stepper.module.css';

export default function Stepper({
  steps = [],
  currentStep = 0,
  orientation = 'horizontal',
  className = '',
}) {
  return (
    <div
      className={`${styles.root} ${orientation === 'vertical' ? styles.vertical : ''} ${className}`}
      role="list"
    >
      {steps.map((step, i) => {
        let status = 'pending';
        if (i < currentStep) status = 'completed';
        else if (i === currentStep) status = 'active';

        return (
          <React.Fragment key={i}>
            <div className={`${styles.step} ${styles[status]}`} role="listitem">
              <span className={styles.circle}>
                {status === 'completed' ? <Check size={14} /> : i + 1}
              </span>
              <span className={styles.stepLabel}>{step.label}</span>
            </div>
            {i < steps.length - 1 && (
              <div
                className={`${styles.connector} ${i < currentStep ? styles.connectorDone : ''}`}
              />
            )}
          </React.Fragment>
        );
      })}
    </div>
  );
}

