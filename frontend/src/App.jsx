import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { CivicProvider } from './context/CivicContext';
import DashboardLayout from './layouts/DashboardLayout';
import OverviewPage from './pages/OverviewPage';
import IssuesPage from './pages/IssuesPage';
import PriorityQueuePage from './pages/PriorityQueuePage';
import RecurringPage from './pages/RecurringPage';
import HotspotMapPage from './pages/HotspotMapPage';
import PredictiveRiskPage from './pages/PredictiveRiskPage';
import ResolverMatchingPage from './pages/ResolverMatchingPage';
import WorksPage from './pages/WorksPage';
import DevInsightsPage from './pages/DevInsightsPage';
import EvidencePage from './pages/EvidencePage';
import ReportPage from './pages/ReportPage';
import CitizenPortalPage from './pages/CitizenPortalPage';
import NgoPortalPage from './pages/NgoPortalPage';
import PublicTransparencyPage from './pages/PublicTransparencyPage';
import BountyBoardPage from './pages/BountyBoardPage';
import ContactsPage from './pages/ContactsPage';
import DataSourcesPage from './pages/DataSourcesPage';
import LimitationsPage from './pages/LimitationsPage';
import AuthPage from './pages/AuthPage';
import GovernanceHubPage from './pages/GovernanceHubPage';
import DecisionLabPage from './pages/DecisionLabPage';
import AdminUsersPage from './pages/AdminUsersPage';

export default function App() {
  return (
    <CivicProvider>
      <BrowserRouter>
        <Routes>
          <Route element={<DashboardLayout />}>
            <Route path="/" element={<OverviewPage />} />
            <Route path="/issues" element={<IssuesPage />} />
            <Route path="/priority" element={<PriorityQueuePage />} />
            <Route path="/recurring" element={<RecurringPage />} />
            <Route path="/map" element={<HotspotMapPage />} />
            <Route path="/predictions" element={<PredictiveRiskPage />} />
            <Route path="/resolver" element={<ResolverMatchingPage />} />
            <Route path="/works" element={<WorksPage />} />
            <Route path="/dev-insights" element={<DevInsightsPage />} />
            <Route path="/evidence" element={<EvidencePage />} />
            <Route path="/reports" element={<ReportPage />} />
            <Route path="/citizen" element={<CitizenPortalPage />} />
            <Route path="/ngo" element={<NgoPortalPage />} />
            <Route path="/public" element={<PublicTransparencyPage />} />
            <Route path="/bounty" element={<BountyBoardPage />} />
            <Route path="/contacts" element={<ContactsPage />} />
            <Route path="/data-sources" element={<DataSourcesPage />} />
            <Route path="/limitations" element={<LimitationsPage />} />
            <Route path="/login" element={<AuthPage />} />
            <Route path="/governance" element={<GovernanceHubPage />} />
            <Route path="/decisionlab" element={<DecisionLabPage />} />
            <Route path="/admin" element={<AdminUsersPage />} />
          </Route>
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </CivicProvider>
  );
}

