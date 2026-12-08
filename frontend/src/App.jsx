import React, { Suspense, lazy } from 'react'
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { Toaster } from 'react-hot-toast'
import { useAuthStore } from './store'
import { Loader2 } from 'lucide-react'

import Layout from './components/dashboard/Layout'

const LandingPage = lazy(() => import('./pages/LandingPage'))
const LoginPage = lazy(() => import('./pages/LoginPage'))
const RegisterPage = lazy(() => import('./pages/RegisterPage'))
const DashboardPage = lazy(() => import('./pages/DashboardPage'))
const InvestigationWorkspacePage = lazy(() => import('./pages/InvestigationWorkspacePage'))
const FilesPage = lazy(() => import('./pages/FilesPage'))
const AnalyticsPage = lazy(() => import('./pages/AnalyticsPage'))
const ForecastPage = lazy(() => import('./pages/ForecastPage'))
const SentimentPage = lazy(() => import('./pages/SentimentPage'))
const AnomalyPage = lazy(() => import('./pages/AnomalyPage'))
const ChatPage = lazy(() => import('./pages/ChatPage'))
const AgentsPage = lazy(() => import('./pages/AgentsPage'))
const ReportsPage = lazy(() => import('./pages/ReportsPage'))
const SettingsPage = lazy(() => import('./pages/SettingsPage'))

function LoadingFallback() {
  return (
    <div className="flex h-screen w-full items-center justify-center bg-[#F7F4ED]">
      <Loader2 className="animate-spin text-[#C75B12]" size={32} />
    </div>
  )
}

function ProtectedRoute({ children }) {
  const { isAuthenticated } = useAuthStore()
  return isAuthenticated ? children : <Navigate to="/login" replace />
}

function PublicRoute({ children }) {
  const { isAuthenticated } = useAuthStore()
  return !isAuthenticated ? children : <Navigate to="/investigations" replace />
}

export default function App() {
  return (
    <BrowserRouter>
      <Toaster
        position="top-right"
        toastOptions={{
          style: { background: '#FAF8F5', color: '#1F1F1F', border: '2px solid #0B3D2E', fontSize: '13px', borderRadius: '4px' },
          success: { iconTheme: { primary: '#0B3D2E', secondary: '#fff' } },
          error: { iconTheme: { primary: '#C75B12', secondary: '#fff' } },
          duration: 3500,
        }}
      />
      <Suspense fallback={<LoadingFallback />}>
        <Routes>
          {/* Public */}
          <Route path="/" element={<LandingPage />} />
          <Route path="/login" element={<PublicRoute><LoginPage /></PublicRoute>} />
          <Route path="/register" element={<PublicRoute><RegisterPage /></PublicRoute>} />

          {/* Protected */}
          <Route element={<ProtectedRoute><Layout /></ProtectedRoute>}>
            <Route path="investigations" element={<InvestigationWorkspacePage />} />
            <Route path="investigations/:id" element={<InvestigationWorkspacePage />} />
            <Route path="dashboard" element={<DashboardPage />} />
            <Route path="files" element={<FilesPage />} />
            <Route path="analytics" element={<AnalyticsPage />} />
            <Route path="forecast" element={<ForecastPage />} />
            <Route path="sentiment" element={<SentimentPage />} />
            <Route path="anomaly" element={<AnomalyPage />} />
            <Route path="chat" element={<ChatPage />} />
            <Route path="agents" element={<AgentsPage />} />
            <Route path="reports" element={<ReportsPage />} />
            <Route path="settings" element={<SettingsPage />} />
          </Route>

          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </Suspense>
    </BrowserRouter>
  )
}
