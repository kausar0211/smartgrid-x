import { Routes, Route, Navigate } from 'react-router-dom'
import Sidebar from './components/layout/Sidebar'
import StatusBar from './components/layout/StatusBar'
import Dashboard from './pages/Dashboard'
import Forecast from './pages/Forecast'
import Simulator from './pages/Simulator'
import Explainability from './pages/Explainability'
import Copilot from './pages/Copilot'

export default function App() {
  return (
    <div className="flex flex-col h-screen bg-bg text-text overflow-hidden">

      {/* Top status bar — always visible */}
      <StatusBar />

      {/* Main layout — sidebar + page content */}
      <div className="flex flex-1 overflow-hidden">
        <Sidebar />
        <main className="flex-1 overflow-y-auto p-6">
          <Routes>
            <Route path="/"            element={<Navigate to="/dashboard" replace />} />
            <Route path="/dashboard"   element={<Dashboard />} />
            <Route path="/forecast"    element={<Forecast />} />
            <Route path="/simulator"   element={<Simulator />} />
            <Route path="/explainability" element={<Explainability />} />
            <Route path="/copilot"     element={<Copilot />} />
          </Routes>
        </main>
      </div>

    </div>
  )
}