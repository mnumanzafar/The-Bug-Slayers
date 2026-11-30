/**
 * Banner — Alert/notification bar with icon
 */
import React from 'react';
import { Info, AlertTriangle, AlertCircle, CheckCircle2, X } from 'lucide-react';
import styles from './Banner.module.css';

const ICON_MAP = {
  info: Info,
  warning: AlertTriangle,
  danger: AlertCircle,
  success: CheckCircle2,
};

export default function Banner({
  variant = 'info',
  icon: CustomIcon,
  title,
  children,
  dismissible = false,
  onDismiss,
  className = '',
}) {
  const IconComp = CustomIcon || ICON_MAP[variant] || Info;

  return (
    <div className={`${styles.root} ${styles[variant]} ${className}`} role="alert">
      <span className={styles.icon}>
        <IconComp size={16} />
      </span>
      <div className={styles.content}>
        {title && <div className={styles.bannerTitle}>{title}</div>}
        {children}
      </div>
      {dismissible && (
        <button className={styles.dismissBtn} onClick={onDismiss} aria-label="Dismiss">
          <X size={14} />
        </button>
      )}
    </div>
  );
}

