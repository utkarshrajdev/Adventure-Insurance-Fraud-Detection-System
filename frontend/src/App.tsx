import { BrowserRouter as Router, Routes, Route } from 'react-router-dom'
import Dashboard from '@pages/Dashboard'
import SubmitClaimPage from '@pages/SubmitClaimPage'
import LandingPage from '@pages/LandingPage'

function App() {
  return (
    <Router>
      <Routes>
        <Route path="/" element={<LandingPage />} />
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/submit-claim" element={<SubmitClaimPage />} />
      </Routes>
    </Router>
  )
}

export default App
