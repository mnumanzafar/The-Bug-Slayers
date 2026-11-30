/**
 * PageHeader — Page title + subtitle + evidence badge + actions
 */
import React from 'react';
import { ChevronRight } from 'lucide-react';
import styles from './PageHeader.module.css';

export default function PageHeader({
  title,
  description,
  badge,
  actions,
  breadcrumbs,
  className = '',
}) {
  return (
    <div className={`${styles.root} ${className}`}>
      <div className={styles.main}>
        {breadcrumbs && breadcrumbs.length > 0 && (
          <nav className={styles.breadcrumbs} aria-label="Breadcrumb">
            {breadcrumbs.map((crumb, i) => {
              const isLast = i === breadcrumbs.length - 1;
              return (
                <React.Fragment key={i}>
                  {isLast ? (
                    <span className={styles.breadcrumbCurrent}>{crumb.label}</span>
                  ) : (
                    <>
                      <a href={crumb.href} className={styles.breadcrumbItem}>
                        {crumb.label}
                      </a>
                      <ChevronRight size={12} className={styles.breadcrumbSep} />
                    </>
                  )}
                </React.Fragment>
              );
            })}
          </nav>
        )}
        <div className={styles.titleRow}>
          <h1 className={styles.title}>{title}</h1>
          {badge}
        </div>
        {description && <p className={styles.description}>{description}</p>}
      </div>
      {actions && <div className={styles.actions}>{actions}</div>}
    </div>
  );
}

