import React, { Suspense, lazy } from 'react';
import { Routes, Route } from 'react-router-dom';
import { AppLayout } from './components/layout/AppLayout';
import { LandingPage } from './pages/LandingPage';
import { OverviewPage } from './pages/OverviewPage';
import { LstPage } from './pages/LstPage';
import { HotspotsPage } from './pages/HotspotsPage';
import { IndicesPage } from './pages/IndicesPage';
import { PersistencePage } from './pages/PersistencePage';
import { ClustersPage } from './pages/ClustersPage';
import { ModelPage } from './pages/ModelPage';
import { MethodologyPage } from './pages/MethodologyPage';
import { NotFoundPage } from './pages/NotFoundPage';

const WardComparisonPage = lazy(() => import('./pages/WardComparisonPage').then((m) => ({ default: m.WardComparisonPage })));
const TemporalAnalysisPage = lazy(() => import('./pages/TemporalAnalysisPage').then((m) => ({ default: m.TemporalAnalysisPage })));
const PlanningIntelligencePage = lazy(() => import('./pages/PlanningIntelligencePage').then((m) => ({ default: m.PlanningIntelligencePage })));
const ReportsExportPage = lazy(() => import('./pages/ReportsExportPage').then((m) => ({ default: m.ReportsExportPage })));

export const App: React.FC = () => {
  return (
    <Suspense
      fallback={
        <div className="h-full w-full flex items-center justify-center text-xs font-mono text-[#19D3C5]">
          Loading module...
        </div>
      }
    >
      <Routes>
        <Route element={<AppLayout />}>
          <Route path="/" element={<LandingPage />} />
          <Route path="/overview" element={<OverviewPage />} />
          <Route path="/lst" element={<LstPage />} />
          <Route path="/hotspots" element={<HotspotsPage />} />
          <Route path="/indices" element={<IndicesPage />} />
          <Route path="/persistence" element={<PersistencePage />} />
          <Route path="/clusters" element={<ClustersPage />} />
          <Route path="/wards" element={<WardComparisonPage />} />
          <Route path="/temporal" element={<TemporalAnalysisPage />} />
          <Route path="/planning" element={<PlanningIntelligencePage />} />
          <Route path="/reports" element={<ReportsExportPage />} />
          <Route path="/model" element={<ModelPage />} />
          <Route path="/methodology" element={<MethodologyPage />} />
          <Route path="*" element={<NotFoundPage />} />
        </Route>
      </Routes>
    </Suspense>
  );
};

export default App;
