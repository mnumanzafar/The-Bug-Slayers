/**
 * Toast — Auto-dismiss notification
 */
import React, { useEffect } from 'react';
import { Info, AlertTriangle, AlertCircle, CheckCircle2, X } from 'lucide-react';
import styles from './Toast.module.css';

const ICON_MAP = {
  info: Info,
  warning: AlertTriangle,
  danger: AlertCircle,
  success: CheckCircle2,
};

export default function Toast({
  variant = 'info',
  message,
  duration = 4000,
  onClose,
}) {
  useEffect(() => {
    if (!duration || !onClose) return;
    const timer = setTimeout(onClose, duration);
    return () => clearTimeout(timer);
  }, [duration, onClose]);

  const IconComp = ICON_MAP[variant] || Info;

  return (
    <div className={`${styles.toast} ${styles[variant]}`} role="status">
      <span className={styles.icon}>
        <IconComp size={16} />
      </span>
      <span className={styles.message}>{message}</span>
      {onClose && (
        <button className={styles.closeBtn} onClick={onClose} aria-label="Dismiss">
          <X size={14} />
        </button>
      )}
    </div>
  );
}

