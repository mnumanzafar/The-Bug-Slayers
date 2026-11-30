/**
 * Root Application Shell (`frontend/src/App.jsx`)
 * Mounts all 21 dedicated Page components within `<AuditProvider>` and `<AppLayout>`.
 */

import React, { useState } from 'react';
import { BrowserRouter, Route, Routes } from 'react-router-dom';
import { AuditProvider, useAudit } from './hooks/useAudit.js';
import { PAGE_ROUTES } from './mock/mockDataStore.js';
import { Banner, Skeleton } from './components/ui/index.js';
import AppLayout from './components/Layout/AppLayout.jsx';
import Sidebar from './components/Layout/Sidebar.jsx';
import Topbar from './components/Layout/Topbar.jsx';
import NextStepBar from './components/Layout/NextStepBar.jsx';
import Footer from './components/Layout/Footer.jsx';
import ExtensionDrawer from './components/Layout/ExtensionDrawer.jsx';

// Core Pages (Pages 1–11)
import InputPage from './pages/InputPage.jsx';
import CrawlStatus from './pages/CrawlStatus.jsx';
import TechnicalSEO from './pages/TechnicalSEO.jsx';
import RetrievalAudit from './pages/RetrievalAudit.jsx';
import ContentAudit from './pages/ContentAudit.jsx';
import RAGEvidence from './pages/RAGEvidence.jsx';
import UnifiedReport from './pages/UnifiedReport.jsx';
import Methodology from './pages/Methodology.jsx';
import BacklinkInsights from './pages/BacklinkInsights.jsx';
import ContentStrategy from './pages/ContentStrategy.jsx';
import CompetitiveComparison from './pages/CompetitiveComparison.jsx';

// Intelligence Pages (Pages 12–21)
import CompetitorDiscovery from './pages/CompetitorDiscovery.jsx';
import SiteHealthAndCrawlerView from './pages/SiteHealthAndCrawlerView.jsx';
import AIVisibilityTracker from './pages/AIVisibilityTracker.jsx';
import BrandTruth from './pages/BrandTruth.jsx';
import ContentAuthenticity from './pages/ContentAuthenticity.jsx';
import OptimizationLab from './pages/OptimizationLab.jsx';
import ExperienceAndImages from './pages/ExperienceAndImages.jsx';
import MonitoringAndGSC from './pages/MonitoringAndGSC.jsx';
import SEOCopilot from './pages/SEOCopilot.jsx';
import ValidationAndBenchmarks from './pages/ValidationAndBenchmarks.jsx';

export const ALL_PAGE_COMPONENTS = {
  1: InputPage,
  2: CrawlStatus,
  3: TechnicalSEO,
  4: RetrievalAudit,
  5: ContentAudit,
  6: RAGEvidence,
  7: UnifiedReport,
  8: Methodology,
  9: BacklinkInsights,
  10: ContentStrategy,
  11: CompetitiveComparison,
  12: CompetitorDiscovery,
  13: SiteHealthAndCrawlerView,
  14: AIVisibilityTracker,
  15: BrandTruth,
  16: ContentAuthenticity,
  17: OptimizationLab,
  18: ExperienceAndImages,
  19: MonitoringAndGSC,
  20: SEOCopilot,
  21: ValidationAndBenchmarks,
};

export function AppShell() {
  const [extOpen, setExtOpen] = useState(false);
  const [extVerified, setExtVerified] = useState(false);
  const { loading, error } = useAudit();

  return (
    <>
      <AppLayout
        sidebar={<Sidebar />}
        topbar={
          <Topbar
            onOpenExtension={() => setExtOpen(true)}
            extVerified={extVerified}
          />
        }
        nextStepBar={<NextStepBar />}
        footer={<Footer />}
      >
        {error && (
          <div style={{ marginBottom: 'var(--space-4)' }}>
            <Banner variant="warning" title="Live API fallback active">
              {error}
            </Banner>
          </div>
        )}
        {loading ? (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
            <Skeleton variant="card" height={90} />
            <Skeleton variant="card" height={240} />
          </div>
        ) : (
          <Routes>
            {PAGE_ROUTES.map((route) => {
              const PageComponent = ALL_PAGE_COMPONENTS[route.id] || InputPage;
              return (
                <Route
                  key={route.id}
                  path={route.path}
                  element={<PageComponent />}
                />
              );
            })}
          </Routes>
        )}
      </AppLayout>

      <ExtensionDrawer
        open={extOpen}
        onClose={() => setExtOpen(false)}
        onOpen={() => setExtOpen(true)}
        extVerified={extVerified}
        setExtVerified={setExtVerified}
      />
    </>
  );
}

export default function App() {
  return (
    <AuditProvider>
      <BrowserRouter>
        <AppShell />
      </BrowserRouter>
    </AuditProvider>
  );
}
