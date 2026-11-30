/**
 * AppLayout — Top-level app shell: sidebar + topbar + content + footer
 */
import React, { useState, createContext, useContext } from 'react';
import styles from './AppLayout.module.css';

// Sidebar collapse context so Topbar/Sidebar/Content can coordinate
const SidebarContext = createContext({ collapsed: false, setCollapsed: () => {} });
export const useSidebar = () => useContext(SidebarContext);

export default function AppLayout({ sidebar, topbar, footer, nextStepBar, children }) {
  const [collapsed, setCollapsed] = useState(false);

  return (
    <SidebarContext.Provider value={{ collapsed, setCollapsed }}>
      <div className={styles.shell}>
        {sidebar}
        <div className={`${styles.mainColumn} ${collapsed ? styles.collapsed : ''}`}>
          {topbar}
          <main className={styles.pageContainer}>
            {children}
          </main>
          {nextStepBar}
          {footer}
        </div>
      </div>
    </SidebarContext.Provider>
  );
}

