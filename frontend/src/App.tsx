import React, { Suspense, lazy } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider } from './store/AuthContext';
import { ProtectedRoute } from './components/shared/ProtectedRoute';
import { LoadingSpinner } from './components/shared/LoadingSpinner';

// Lazy-loaded routes for optimal chunk loading
const Login = lazy(() => import('./pages/Login').then((m) => ({ default: m.Login })));
const Overview = lazy(() => import('./pages/Overview').then((m) => ({ default: m.Overview })));
const Transactions = lazy(() => import('./pages/Transactions').then((m) => ({ default: m.Transactions })));
const Alerts = lazy(() => import('./pages/Alerts').then((m) => ({ default: m.Alerts })));
const Cases = lazy(() => import('./pages/Cases').then((m) => ({ default: m.Cases })));
const Entities = lazy(() => import('./pages/Entities').then((m) => ({ default: m.Entities })));
const GraphInvestigation = lazy(() => import('./pages/GraphInvestigation').then((m) => ({ default: m.GraphInvestigation })));
const MLAnalytics = lazy(() => import('./pages/MLAnalytics').then((m) => ({ default: m.MLAnalytics })));
const AIAssistant = lazy(() => import('./pages/AIAssistant').then((m) => ({ default: m.AIAssistant })));
const SystemPerformance = lazy(() => import('./pages/SystemPerformance').then((m) => ({ default: m.SystemPerformance })));

export const App: React.FC = () => {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Suspense
          fallback={
            <div className="min-h-screen bg-[#080B09] flex items-center justify-center">
              <LoadingSpinner message="Initializing Cyber Intelligence workspace..." size="lg" />
            </div>
          }
        >
          <Routes>
            {/* Public Authentication Route */}
            <Route path="/login" element={<Login />} />

            {/* Protected Financial Threat Intelligence Routes */}
            <Route element={<ProtectedRoute />}>
              <Route path="/" element={<Overview />} />
              <Route path="/transactions" element={<Transactions />} />
              <Route path="/alerts" element={<Alerts />} />
              <Route path="/cases" element={<Cases />} />
              <Route path="/entities" element={<Entities />} />
              <Route path="/graph" element={<GraphInvestigation />} />
              <Route path="/ml" element={<MLAnalytics />} />
              <Route path="/assistant" element={<AIAssistant />} />
              <Route path="/system" element={<SystemPerformance />} />
            </Route>

            {/* Catch-all redirect */}
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </Suspense>
      </BrowserRouter>
    </AuthProvider>
  );
};

export default App;
