import React from 'react'
import { Routes, Route, Navigate } from 'react-router-dom'
import TextToImage from './pages/TextToImage.jsx'
import ImageToVideo from './pages/ImageToVideo.jsx'
import TextToVideo from './pages/TextToVideo.jsx'
import Settings from './pages/Settings.jsx'
import Profile from './pages/Profile.jsx'
import GoogleOAuthCallback from './pages/GoogleOAuthCallback.jsx'
import AIWorkflows from './pages/AIWorkflows.jsx'
import CreateWorkflow from './pages/CreateWorkflow.jsx'
import WorkflowTypeSelection from './pages/WorkflowTypeSelection.jsx'
import { MainLayout } from './components/layout/index.js'
import { ProtectedRoute } from './components/auth/index.js'
import { AuthProvider } from './contexts/AuthContext.jsx'
import { SettingsProvider } from './contexts/SettingsContext.jsx'
import { WorkflowProvider } from './contexts/WorkflowContext.jsx'
import { WorkflowUserIdSync } from './components/WorkflowUserIdSync.jsx'
import { ROUTES, ROUTE_PATHS, DEFAULT_ROUTE, PATH_OAUTH_CALLBACK } from './constants/routes.js'

function OAuthLayout() {
  return (
    <AuthProvider>
      <SettingsProvider>
        <WorkflowProvider>
          <WorkflowUserIdSync />
          <GoogleOAuthCallback />
        </WorkflowProvider>
      </SettingsProvider>
    </AuthProvider>
  )
}

function MainApp() {
  return (
    <AuthProvider>
      <SettingsProvider>
        <WorkflowProvider>
          <WorkflowUserIdSync />
          <ProtectedRoute>
            <MainLayout />
          </ProtectedRoute>
        </WorkflowProvider>
      </SettingsProvider>
    </AuthProvider>
  )
}

export default function App() {
  return (
    <Routes>
      <Route path={PATH_OAUTH_CALLBACK} element={<OAuthLayout />} />
      <Route path="/" element={<MainApp />}>
        <Route index element={<Navigate to={ROUTE_PATHS[DEFAULT_ROUTE]} replace />} />
        <Route path="text-to-image" element={<TextToImage />} />
        <Route path="image-to-video" element={<ImageToVideo />} />
        <Route path="text-to-video" element={<TextToVideo />} />
        <Route path="ai-composer" element={<AIWorkflows />} />
        <Route path="workflow-type-selection" element={<WorkflowTypeSelection />} />
        <Route path="create-workflow" element={<CreateWorkflow />} />
        <Route path="settings" element={<Settings />} />
        <Route path="profile" element={<Profile />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
