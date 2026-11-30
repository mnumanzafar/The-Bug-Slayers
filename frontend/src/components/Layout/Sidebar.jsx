/**
 * Sidebar — Redesigned navigation
 * 248px expanded / 64px collapsed, 7 groups, lucide icons, plain labels
 * Preserves: data-testid="sidebar-drawer", data-testid="sidebar-collapse-toggle"
 */
import React, { useState } from 'react';
import { NavLink, useLocation } from 'react-router-dom';
import {
  FolderOpen, HeartPulse, Eye, FileText, Swords, Wrench, Activity,
  Plus, Radio, Settings, BarChart3, LayoutGrid, Link, FileBarChart,
  BookOpen, Link2, Map, GitCompare, Search, ShieldCheck, Fingerprint,
  FlaskConical, Smartphone, MessageSquare, TestTube,
  PanelLeftClose, PanelLeftOpen, ChevronRight,
} from 'lucide-react';
import { PAGE_ROUTES } from '../../mock/mockDataStore.js';
import { useAudit } from '../../hooks/useAudit.js';
import { useSidebar } from './AppLayout.jsx';
import styles from './Sidebar.module.css';

/* ── Sidebar IA (7 groups) ──────────────────────── */

export const PAGE_ICONS = {
  1: Plus, 2: Radio, 3: Settings, 4: BarChart3, 5: LayoutGrid,
  6: Link, 7: FileBarChart, 8: BookOpen, 9: Link2, 10: Map,
  11: GitCompare, 12: Search, 13: HeartPulse, 14: Eye, 15: ShieldCheck,
  16: Fingerprint, 17: FlaskConical, 18: Smartphone, 19: Activity,
  20: MessageSquare, 21: TestTube,
};

export const PAGE_LABELS = {
  1: 'New audit', 2: 'Audit progress', 3: 'Technical checks',
  4: 'AI retrieval', 5: 'Content coverage', 6: 'Evidence explorer',
  7: 'Audit report', 8: 'Methodology', 9: 'Backlinks',
  10: 'Content plan', 11: 'Compare sites', 12: 'Find competitors',
  13: 'Site health', 14: 'AI visibility', 15: 'Brand accuracy',
  16: 'Content originality', 17: 'Optimization lab', 18: 'Mobile & images',
  19: 'Monitoring', 20: 'Copilot', 21: 'Validation',
};

export const NAV_GROUPS = [
  { id: 'workspace',     icon: FolderOpen, label: 'Workspace',       title: 'Workspace',       pageIds: [1, 2, 7] },
  { id: 'site-health',   icon: HeartPulse, label: 'Site health',     title: 'Site health',     pageIds: [3, 13, 18] },
  { id: 'ai-visibility', icon: Eye,        label: 'AI visibility',   title: 'AI visibility',   pageIds: [4, 14, 15] },
  { id: 'content',       icon: FileText,   label: 'Content',         title: 'Content',         pageIds: [5, 6, 16, 10] },
  { id: 'competition',   icon: Swords,     label: 'Competition',     title: 'Competition',     pageIds: [12, 11, 9] },
  { id: 'improve',       icon: Wrench,     label: 'Improve',         title: 'Improve',         pageIds: [17, 20] },
  { id: 'monitor',       icon: Activity,   label: 'Monitor & trust', title: 'Monitor & trust', pageIds: [19, 21, 8] },
];

// Backward compatibility alias for legacy Header.jsx
export const ACCORDION_GROUPS = NAV_GROUPS;

export default function Sidebar() {
  const { bundle, setJobId } = useAudit();
  const { collapsed, setCollapsed } = useSidebar();
  const location = useLocation();
  const [searchQuery, setSearchQuery] = useState('');
  const [openGroups, setOpenGroups] = useState(() =>
    Object.fromEntries(NAV_GROUPS.map((g) => [g.id, true]))
  );

  const recentAudits = bundle?.recentAudits || [];
  const routeById = Object.fromEntries(PAGE_ROUTES.map((r) => [r.id, r]));
  const filter = searchQuery.trim().toLowerCase();

  const toggleGroup = (id) => setOpenGroups((p) => ({ ...p, [id]: !p[id] }));

  const isRouteActive = (path) =>
    path === '/' ? location.pathname === '/' : location.pathname.startsWith(path);

  return (
    <aside
      className={`${styles.sidebar} ${collapsed ? styles.collapsed : ''}`}
      aria-label="Primary Platform Navigation"
      data-testid="sidebar-drawer"
    >
      {/* Brand */}
      <div className={styles.brand}>
        <img src="/mnz-icon.png" alt="MNZ Technology & Innovation Solutions" className={styles.logo} />
        <div className={styles.brandText}>
          <div className={styles.brandName}>The Bug Slayers</div>
          <div className={styles.brandSub}>AI SEO &amp; GEO Platform</div>
        </div>
        <button
          type="button"
          className={styles.collapseBtn}
          onClick={() => setCollapsed(!collapsed)}
          data-testid="sidebar-collapse-toggle"
          aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
        >
          {collapsed ? <PanelLeftOpen size={16} /> : <PanelLeftClose size={16} />}
        </button>
      </div>

      {/* Search */}
      {!collapsed && (
        <div className={styles.searchWrap}>
          <input
            type="search"
            className={styles.searchInput}
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Filter pages..."
            aria-label="Filter navigation"
          />
        </div>
      )}

      {/* Nav Groups */}
      <nav className={styles.navArea}>
        {NAV_GROUPS.map((group) => {
          const GroupIcon = group.icon;
          const groupRoutes = group.pageIds
            .map((id) => routeById[id])
            .filter(Boolean)
            .filter(
              (r) =>
                !filter ||
                r.label.toLowerCase().includes(filter) ||
                (PAGE_LABELS[r.id] || '').toLowerCase().includes(filter) ||
                group.label.toLowerCase().includes(filter)
            );

          if (filter && groupRoutes.length === 0) return null;

          const hasActive = groupRoutes.some((r) => isRouteActive(r.path));
          const isOpen = collapsed || Boolean(filter) || openGroups[group.id] || hasActive;

          return (
            <div key={group.id} className={styles.group}>
              {!collapsed && (
                <button
                  type="button"
                  className={`${styles.groupHeader} ${hasActive ? styles.groupActive : ''}`}
                  onClick={() => toggleGroup(group.id)}
                  aria-expanded={isOpen}
                  data-testid={`accordion-${group.id}`}
                >
                  <GroupIcon size={14} className={styles.groupIcon} />
                  {group.label}
                  <ChevronRight
                    size={12}
                    className={`${styles.groupChevron} ${isOpen ? styles.groupChevronOpen : ''}`}
                  />
                </button>
              )}

              {isOpen &&
                groupRoutes.map((route) => {
                  const PageIcon = PAGE_ICONS[route.id] || FileText;
                  const label = PAGE_LABELS[route.id] || route.label;
                  return (
                    <NavLink
                      key={route.id}
                      to={route.path}
                      end={route.path === '/'}
                      title={label}
                      className={({ isActive }) =>
                        `${styles.navItem} ${isActive ? styles.active : ''}`
                      }
                    >
                      <PageIcon size={16} className={styles.navItemIcon} />
                      <span className={styles.navLabel}>{label}</span>
                    </NavLink>
                  );
                })}
            </div>
          );
        })}
      </nav>

      {/* Recent Audits */}
      {!collapsed && recentAudits.length > 0 && (
        <div className={styles.recentSection}>
          <div className={styles.recentTitle}>Recent audits</div>
          {recentAudits.map((item) => (
            <div
              key={item.job_id}
              className={styles.recentItem}
              onClick={() => setJobId(item.job_id)}
            >
              <div className={styles.recentUrl}>
                {item.target_url.replace(/^https?:\/\//, '')}
              </div>
              <div className={styles.recentScore}>
                Score:{' '}
                <span className={styles.recentScoreValue}>
                  {item.unified_score_v2}
                </span>
              </div>
            </div>
          ))}
        </div>
      )}
    </aside>
  );
}
