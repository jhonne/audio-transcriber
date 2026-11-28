import { Routes, Route, NavLink } from 'react-router-dom'
import { useState, useEffect } from 'react'
import Dashboard from './pages/Dashboard'
import Upload from './pages/Upload'
import JobQueue from './pages/JobQueue'
import Editor from './pages/Editor'
import Settings from './pages/Settings'

function getInitialDarkMode() {
  const saved = localStorage.getItem('darkMode')
  if (saved !== null) {
    return JSON.parse(saved)
  }
  return window.matchMedia('(prefers-color-scheme: dark)').matches
}

function App() {
  const [darkMode, setDarkMode] = useState(getInitialDarkMode)

  useEffect(() => {
    if (darkMode) {
      document.body.classList.add('dark')
    } else {
      document.body.classList.remove('dark')
    }
    localStorage.setItem('darkMode', JSON.stringify(darkMode))
  }, [darkMode])

  return (
    <div className="app">
      <nav className="sidebar">
        <div className="logo">Audio Transcriber</div>
        <NavLink to="/" className="nav-item" end>Dashboard</NavLink>
        <NavLink to="/upload" className="nav-item">Upload</NavLink>
        <NavLink to="/jobs" className="nav-item">Job Queue</NavLink>
        <NavLink to="/editor" className="nav-item">Editor</NavLink>
        <NavLink to="/settings" className="nav-item">Settings</NavLink>

        <div style={{ marginTop: 'auto', padding: '8px' }}>
          <button
            onClick={() => setDarkMode(!darkMode)}
            className="btn-secondary"
            style={{ width: '100%', fontSize: '13px' }}
          >
            {darkMode ? '☀ Light' : '🌙 Dark'}
          </button>
        </div>
      </nav>
      <main className="content">
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/upload" element={<Upload />} />
          <Route path="/jobs" element={<JobQueue />} />
          <Route path="/editor" element={<Editor />} />
          <Route path="/settings" element={<Settings />} />
        </Routes>
      </main>
    </div>
  )
}

export default App
