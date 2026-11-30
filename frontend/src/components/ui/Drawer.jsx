/**
 * Drawer — Slide-in side panel
 */
import React, { useEffect, useCallback } from 'react';
import { X } from 'lucide-react';
import styles from './Drawer.module.css';

export default function Drawer({
  open = false,
  onClose,
  title,
  side = 'end',
  width = 420,
  children,
}) {
  const handleKeyDown = useCallback(
    (e) => { if (e.key === 'Escape') onClose?.(); },
    [onClose]
  );

  useEffect(() => {
    if (!open) return;
    document.addEventListener('keydown', handleKeyDown);
    const prev = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    return () => {
      document.removeEventListener('keydown', handleKeyDown);
      document.body.style.overflow = prev;
    };
  }, [open, handleKeyDown]);

  if (!open) return null;

  return (
    <>
      <div className={styles.backdrop} onClick={onClose} />
      <aside
        className={`${styles.panel} ${styles[side]}`}
        style={{ width }}
        role="dialog"
        aria-modal="true"
        aria-label={title}
      >
        {title && (
          <div className={styles.header}>
            <h2 className={styles.title}>{title}</h2>
            <button className={styles.closeBtn} onClick={onClose} aria-label="Close">
              <X size={18} />
            </button>
          </div>
        )}
        <div className={styles.body}>{children}</div>
      </aside>
    </>
  );
}

