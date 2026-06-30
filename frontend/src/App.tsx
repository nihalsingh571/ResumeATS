import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import Layout from './components/layout/Layout'
import Dashboard from './pages/Dashboard/Dashboard'
import UploadResume from './pages/Upload/UploadResume'
import AnalyzeJD from './pages/Generate/AnalyzeJD'
import ATSDashboard from './pages/Generate/ATSDashboard'
import ResumePreview from './pages/Generate/ResumePreview'
import History from './pages/History/History'
import ProjectBank from './pages/ProjectBank/ProjectBank'

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  return <>{children}</>
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        {/* Redirect login/register to main dashboard */}
        <Route path="/login"    element={<Navigate to="/" replace />} />
        <Route path="/register" element={<Navigate to="/" replace />} />

        {/* Protected */}
        <Route path="/" element={
          <ProtectedRoute>
            <Layout />
          </ProtectedRoute>
        }>
          <Route index               element={<Dashboard />} />
          <Route path="upload"       element={<UploadResume />} />
          <Route path="projects"     element={<ProjectBank />} />
          <Route path="analyze"      element={<AnalyzeJD />} />
          <Route path="results/:id"  element={<ATSDashboard />} />
          <Route path="preview/:id"  element={<ResumePreview />} />
          <Route path="history"      element={<History />} />
        </Route>

        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  )
}
