import { BrowserRouter, Route, Routes } from 'react-router-dom'
import { Layout } from './components/Layout'
import { LessonWorkspacePage } from './pages/LessonWorkspacePage'
import { LibraryPage } from './pages/LibraryPage'
import { LiveSimulationPage } from './pages/LiveSimulationPage'

export function App() {
  return (
    <BrowserRouter>
      <Layout>
        <Routes>
          <Route path="/" element={<LibraryPage />} />
          <Route path="/lessons/:videoId" element={<LessonWorkspacePage />} />
          <Route path="/simulation" element={<LiveSimulationPage />} />
        </Routes>
      </Layout>
    </BrowserRouter>
  )
}

export default App
