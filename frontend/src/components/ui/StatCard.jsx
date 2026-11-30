/**
 * StatCard — Metric card: big number + label + optional trend
 */
import React from 'react';
import { TrendingUp, TrendingDown, Minus } from 'lucide-react';
import styles from './StatCard.module.css';

const TREND_MAP = {
  up:   { cls: styles.trendUp,   Icon: TrendingUp },
  down: { cls: styles.trendDown, Icon: TrendingDown },
  flat: { cls: styles.trendFlat, Icon: Minus },
};

export default function StatCard({
  label,
  value,
  suffix,
  trend,
  icon: CardIcon,
  className = '',
}) {
  const trendConfig = trend?.direction ? TREND_MAP[trend.direction] : null;

  return (
    <div className={`${styles.root} ${className}`}>
      <div className={styles.topRow}>
        <span className={styles.label}>{label}</span>
        {CardIcon && (
          <span className={styles.iconWrap}>
            <CardIcon size={16} />
          </span>
        )}
      </div>
      <div className={styles.valueRow}>
        <span className={styles.value}>{value}</span>
        {suffix && <span className={styles.suffix}>{suffix}</span>}
        {trendConfig && (
          <span className={`${styles.trend} ${trendConfig.cls}`}>
            <trendConfig.Icon size={12} />
            {trend.value}
          </span>
        )}
      </div>
    </div>
  );
}

