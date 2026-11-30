/**
 * DataTable — Token-based data table with columns config
 */
import React from 'react';
import styles from './DataTable.module.css';

export default function DataTable({
  columns = [],
  rows = [],
  compact = false,
  striped = false,
  stickyHeader = false,
  emptyMessage = 'No data available',
  className = '',
  ...rest
}) {
  const wrapClasses = [
    styles.wrap,
    className,
  ].filter(Boolean).join(' ');

  const tableClasses = [
    styles.table,
    compact ? styles.compact : '',
    striped ? styles.striped : '',
    stickyHeader ? styles.stickyHeader : '',
  ].filter(Boolean).join(' ');

  const alignClass = (align) => {
    if (align === 'end') return styles.alignEnd;
    if (align === 'center') return styles.alignCenter;
    return '';
  };

  return (
    <div className={wrapClasses} {...rest}>
      <table className={tableClasses}>
        <thead>
          <tr>
            {columns.map((col) => (
              <th
                key={col.key}
                className={`${styles.th} ${alignClass(col.align)}`}
                style={col.width ? { width: col.width } : undefined}
              >
                {col.header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.length === 0 ? (
            <tr>
              <td colSpan={columns.length} className={styles.emptyRow}>
                {emptyMessage}
              </td>
            </tr>
          ) : (
            rows.map((row, idx) => (
              <tr key={row.id ?? idx} className={styles.tr}>
                {columns.map((col) => (
                  <td
                    key={col.key}
                    className={`${styles.td} ${alignClass(col.align)}`}
                  >
                    {col.render ? col.render(row[col.key], row, idx) : row[col.key]}
                  </td>
                ))}
              </tr>
            ))
          )}
        </tbody>
      </table>
    </div>
  );
}

