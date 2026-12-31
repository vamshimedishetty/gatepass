import { Navigate, Route, Routes } from 'react-router-dom';
import LandingPage from './pages/LandingPage';
import TeamsPage from './pages/TeamsPage';
import ImportPage from './pages/ImportPage';
import ScannerPage from './pages/ScannerPage';
import DashboardPage from './pages/DashboardPage';
import LoginPage from './pages/LoginPage';
import UsersPage from './pages/UsersPage';
import AuditPage from './pages/AuditPage';
import DistributionPage from './pages/DistributionPage';
import CommsPage from './pages/CommsPage';
import FoodPage from './pages/FoodPage';
import AnnouncementBanner from './components/AnnouncementBanner';
import AuthBar from './components/AuthBar';
import { getToken, getUser } from './services/authService';
import type { Role } from './types/auth';
import type { ReactNode } from 'react';

function Guard({ roles, children }: { roles: Role[]; children: ReactNode }) {
  const user = getUser();
  if (!getToken() || !user) return <Navigate to="/login" replace />;
  if (!roles.includes(user.role))
    return (
      <main className="mx-auto max-w-xl px-6 py-16">
        <h1 className="text-2xl font-bold text-[#DC2626]">Access denied</h1>
        <p className="mt-2 text-[#52627A]">Your role ({user.role}) cannot open this page.</p>
      </main>
    );
  return <>{children}</>;
}

export default function App() {
  const user = getUser();
  return (
    <>
      <AuthBar />
      {/* Offset for desktop sidebar / phone bottom nav when logged in */}
      <div className={user ? 'pb-24 lg:pb-0 lg:pl-60' : ''}>
        <AnnouncementBanner />
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/teams" element={<Guard roles={['admin']}><TeamsPage /></Guard>} />
          <Route path="/import" element={<Guard roles={['admin']}><ImportPage /></Guard>} />
          <Route path="/distribution" element={<Guard roles={['admin']}><DistributionPage /></Guard>} />
          <Route path="/food" element={<Guard roles={['admin']}><FoodPage /></Guard>} />
          <Route path="/users" element={<Guard roles={['admin']}><UsersPage /></Guard>} />
          <Route path="/scanner" element={<Guard roles={['admin', 'supervisor', 'volunteer']}><ScannerPage /></Guard>} />
          <Route path="/dashboard" element={<Guard roles={['admin', 'supervisor']}><DashboardPage /></Guard>} />
          <Route path="/comms" element={<Guard roles={['admin', 'supervisor', 'volunteer']}><CommsPage /></Guard>} />
          <Route path="/audit" element={<Guard roles={['admin', 'supervisor']}><AuditPage /></Guard>} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </div>
    </>
  );
}
