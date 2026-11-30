/**
 * EmptyState — Centered empty placeholder with optional action
 */
import React from 'react';
import { Inbox } from 'lucide-react';
import Button from './Button';
import styles from './EmptyState.module.css';

export default function EmptyState({
  icon: Icon = Inbox,
  title = 'No data yet',
  description,
  action,
  className = '',
}) {
  return (
    <div className={`${styles.root} ${className}`}>
      <div className={styles.icon}>
        <Icon size={40} strokeWidth={1.5} />
      </div>
      <h3 className={styles.title}>{title}</h3>
      {description && <p className={styles.description}>{description}</p>}
      {action && (
        <div className={styles.action}>
          <Button {...action} />
        </div>
      )}
    </div>
  );
}

