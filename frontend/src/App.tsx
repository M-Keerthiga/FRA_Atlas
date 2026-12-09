import React, { useState } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider, useAuth } from "./contexts/AuthContext";
import { RealtimeProvider } from "./contexts/RealtimeContext";
import { ToastProvider } from "./contexts/ToastContext";
import { TopBar } from "./components/TopBar";
import { Footer } from "./components/Footer";
import { LoginModal } from "./components/LoginModal";
import { HomePage } from "./pages/HomePage";
import { AtlasPage } from "./pages/AtlasPage";
import { ClaimsPage } from "./pages/ClaimsPage";
import { FormsPage } from "./pages/FormsPage";
import { DigitizationPage } from "./pages/DigitizationPage";
import { CommunitiesPage } from "./pages/CommunitiesPage";
import { GuidancePage } from "./pages/GuidancePage";
import { AnalyticsPage } from "./pages/AnalyticsPage";
import { ReportsPage } from "./pages/ReportsPage";
import { TasksPage } from "./pages/TasksPage";
import { LoginPage } from "./pages/LoginPage";
import { ViewerPortalPage } from "./pages/ViewerPortalPage";
import { BlockOfficerPage } from "./pages/BlockOfficerPage";
import { AdminGovernancePage } from "./pages/AdminGovernancePage";

const RequireAdmin: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { isAdmin, loading } = useAuth();
  if (loading) return null;
  if (!isAdmin) return <Navigate to="/login" replace />;
  return <>{children}</>;
};

const RequireBlockPortal: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, isBlockOfficer, isAdmin, loading } = useAuth();
  if (loading) return null;
  if (!user || (!isBlockOfficer && !isAdmin)) return <Navigate to="/login" replace />;
  return <>{children}</>;
};

const RoleHomeLanding: React.FC = () => {
  const { portalType, user, loading } = useAuth();
  if (loading) return null;
  if (user && portalType === "block_officer") return <Navigate to="/block-portal" replace />;
  return <HomePage />;
};

export const App: React.FC = () => {
  const [loginOpen, setLoginOpen] = useState(false);

  return (
    <AuthProvider>
      <ToastProvider>
        <RealtimeProvider>
          <BrowserRouter>
            <div className="app-shell">
              <TopBar onOpenLogin={() => setLoginOpen(true)} />
              <Routes>
                <Route path="/" element={<RoleHomeLanding />} />
                <Route path="/login" element={<LoginPage />} />
                <Route path="/portal" element={<ViewerPortalPage />} />
                <Route
                  path="/block-portal"
                  element={
                    <RequireBlockPortal>
                      <BlockOfficerPage />
                    </RequireBlockPortal>
                  }
                />
                <Route
                  path="/admin"
                  element={
                    <RequireAdmin>
                      <AdminGovernancePage />
                    </RequireAdmin>
                  }
                />
                <Route path="/atlas" element={<AtlasPage />} />
                <Route path="/communities" element={<CommunitiesPage />} />
                <Route path="/claims" element={<ClaimsPage />} />
                <Route path="/forms" element={<FormsPage />} />
                <Route path="/digitization" element={<DigitizationPage />} />
                <Route path="/guidance" element={<GuidancePage />} />
                <Route path="/analytics" element={<AnalyticsPage />} />
                <Route path="/reports" element={<ReportsPage />} />
                <Route path="/tasks" element={<TasksPage />} />
                <Route path="*" element={<Navigate to="/" replace />} />
              </Routes>
              <Footer />
              <LoginModal open={loginOpen} onClose={() => setLoginOpen(false)} />
            </div>
          </BrowserRouter>
        </RealtimeProvider>
      </ToastProvider>
    </AuthProvider>
  );
};

export default App;
