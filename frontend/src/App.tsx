import { BrowserRouter, Route, Routes } from 'react-router-dom'
import { Layout } from './components/Layout'
import { LicensingProvider } from './licensing/LicensingContext'
import { LessonWorkspacePage } from './pages/LessonWorkspacePage'
import { LibraryPage } from './pages/LibraryPage'
import { LicenseAccessPage } from './pages/LicenseAccessPage'
import { LiveSimulationPage } from './pages/LiveSimulationPage'

export function App() {
  return (
    <BrowserRouter>
      <LicensingProvider>
        <Layout>
          <Routes>
            <Route path="/" element={<LibraryPage />} />
            <Route path="/lessons/:videoId" element={<LessonWorkspacePage />} />
            <Route path="/simulation" element={<LiveSimulationPage />} />
            <Route path="/license" element={<LicenseAccessPage />} />
          </Routes>
        </Layout>
      </LicensingProvider>
    </BrowserRouter>
  )
}

export default App
