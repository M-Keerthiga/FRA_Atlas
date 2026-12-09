import React, { useState } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider } from "./contexts/AuthContext";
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

export const App: React.FC = () => {
  const [loginOpen, setLoginOpen] = useState(false);

  return (
    <AuthProvider>
      <ToastProvider>
        <BrowserRouter>
          <div className="app-shell">
            <TopBar onOpenLogin={() => setLoginOpen(true)} />
            <Routes>
              <Route path="/" element={<HomePage />} />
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
      </ToastProvider>
    </AuthProvider>
  );
};

export default App;
