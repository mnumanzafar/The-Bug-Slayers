/**
 * Section — Content section with optional collapse
 */
import React, { useState } from 'react';
import { ChevronRight } from 'lucide-react';
import styles from './Section.module.css';

export default function Section({
  title,
  description,
  badge,
  collapsible = false,
  defaultOpen = true,
  children,
  className = '',
}) {
  const [open, setOpen] = useState(defaultOpen);

  return (
    <section className={`${styles.root} ${className}`}>
      <div className={styles.header}>
        <div className={styles.headerLeft}>
          <div className={styles.titleRow}>
            {collapsible ? (
              <button
                className={styles.collapseBtn}
                onClick={() => setOpen(!open)}
                aria-expanded={open}
              >
                <ChevronRight
                  size={14}
                  className={`${styles.chevron} ${open ? styles.chevronOpen : ''}`}
                />
                <span className={styles.title}>{title}</span>
              </button>
            ) : (
              <h3 className={styles.title}>{title}</h3>
            )}
            {badge}
          </div>
          {description && <p className={styles.description}>{description}</p>}
        </div>
      </div>
      <div className={`${styles.body} ${!open && collapsible ? styles.bodyHidden : ''}`}>
        {children}
      </div>
    </section>
  );
}

