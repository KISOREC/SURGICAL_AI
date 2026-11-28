import { Suspense, lazy } from 'react'
import { BrowserRouter, Route, Routes } from 'react-router-dom'
import { Layout } from './components/Layout'
import { LicensingProvider } from './licensing/LicensingContext'

const OverviewPage = lazy(() =>
  import('./pages/OverviewPage').then((m) => ({ default: m.OverviewPage })),
)
const LibraryPage = lazy(() =>
  import('./pages/LibraryPage').then((m) => ({ default: m.LibraryPage })),
)
const LessonWorkspacePage = lazy(() =>
  import('./pages/LessonWorkspacePage').then((m) => ({ default: m.LessonWorkspacePage })),
)
const LiveSimulationPage = lazy(() =>
  import('./pages/LiveSimulationPage').then((m) => ({ default: m.LiveSimulationPage })),
)
const SessionReplayPage = lazy(() =>
  import('./pages/SessionReplayPage').then((m) => ({ default: m.SessionReplayPage })),
)
const AssessmentsPage = lazy(() =>
  import('./pages/AssessmentsPage').then((m) => ({ default: m.AssessmentsPage })),
)
const EducatorWorkspacePage = lazy(() =>
  import('./pages/EducatorWorkspacePage').then((m) => ({
    default: m.EducatorWorkspacePage,
  })),
)
const CapabilitiesRoadmapPage = lazy(() =>
  import('./pages/CapabilitiesRoadmapPage').then((m) => ({
    default: m.CapabilitiesRoadmapPage,
  })),
)
const LicenseAccessPage = lazy(() =>
  import('./pages/LicenseAccessPage').then((m) => ({ default: m.LicenseAccessPage })),
)

function RouteFallback() {
  return (
    <div className="rounded-2xl border border-slate-200 bg-white shadow-xs p-8 text-center text-xs text-slate-500">
      Loading Surgical AI module...
    </div>
  )
}

export function App() {
  return (
    <BrowserRouter>
      <LicensingProvider>
        <Layout>
          <Suspense fallback={<RouteFallback />}>
            <Routes>
              <Route path="/" element={<OverviewPage />} />
              <Route path="/library" element={<LibraryPage />} />
              <Route path="/workspace" element={<LessonWorkspacePage />} />
              <Route path="/lessons/:videoId" element={<LessonWorkspacePage />} />
              <Route path="/simulation" element={<LiveSimulationPage />} />
              <Route path="/replay" element={<SessionReplayPage />} />
              <Route path="/assessments" element={<AssessmentsPage />} />
              <Route path="/educator" element={<EducatorWorkspacePage />} />
              <Route path="/capabilities" element={<CapabilitiesRoadmapPage />} />
              <Route path="/settings" element={<LicenseAccessPage />} />
              <Route path="/license" element={<LicenseAccessPage />} />
            </Routes>
          </Suspense>
        </Layout>
      </LicensingProvider>
    </BrowserRouter>
  )
}

export default App
