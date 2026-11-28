import { useEffect } from 'react'
import { useJobStore } from '../stores/jobStore'
import { useSettingsStore } from '../stores/settingsStore'

function Dashboard() {
  const { jobs, loading, error, fetchJobs, getStats, deleteJob } = useJobStore()
  const { autoRefresh, refreshInterval } = useSettingsStore()

  useEffect(() => {
    fetchJobs()
    if (!autoRefresh) return
    const interval = setInterval(fetchJobs, refreshInterval || 5000)
    return () => clearInterval(interval)
  }, [fetchJobs, autoRefresh, refreshInterval])

  const stats = getStats()

  const formatSize = (bytes) => {
    if (bytes === 0) return '0 B'
    const k = 1024
    const sizes = ['B', 'KB', 'MB', 'GB']
    const i = Math.floor(Math.log(bytes) / Math.log(k))
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
  }

  const handleDelete = async (job) => {
    if (!confirm(`Delete job "${job.original_filename || job.filename}"?`)) return
    try {
      await deleteJob(job.id)
    } catch (err) {
      alert('Failed to delete job: ' + err.message)
    }
  }

  if (loading && jobs.length === 0) {
    return <div className="page"><div className="loading">Loading...</div></div>
  }

  if (error) {
    return <div className="page"><div className="error">{error}</div></div>
  }

  return (
    <div className="page dashboard">
      <h1>Dashboard</h1>
      <div className="stats-grid">
        <div className="stat-card">
          <div className="stat-value">{stats.total}</div>
          <div className="stat-label">Total Jobs</div>
        </div>
        <div className="stat-card">
          <div className="stat-value">{stats.processing}</div>
          <div className="stat-label">Processing</div>
        </div>
        <div className="stat-card">
          <div className="stat-value">{stats.completed}</div>
          <div className="stat-label">Completed</div>
        </div>
        <div className="stat-card">
          <div className="stat-value">{stats.error}</div>
          <div className="stat-label">Errors</div>
        </div>
        <div className="stat-card">
          <div className="stat-value">{formatSize(stats.totalSize)}</div>
          <div className="stat-label">Total Storage</div>
        </div>
      </div>
      <div className="recent-jobs">
        <h2>Recent Jobs</h2>
        {jobs.length === 0 ? (
          <p className="empty">No jobs yet. <a href="/upload">Upload a file</a> to get started.</p>
        ) : (
          <div className="job-list">
            {jobs.slice(0, 10).map((job) => (
              <div key={job.id} className={`job-card status-${job.status}`}>
                <div className="job-info">
                  <span className="job-name">{job.original_filename || job.filename}</span>
                  <span className="job-status">{job.status}</span>
                </div>
                <div className="job-meta">
                  <div className="job-progress">
                    <div className="progress-bar" style={{ width: `${job.progress || 0}%` }} />
                  </div>
                  <button
                    onClick={() => handleDelete(job)}
                    className="btn-icon btn-icon-danger"
                    title="Delete job"
                  >
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                      <polyline points="3 6 5 6 21 6" />
                      <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" />
                      <line x1="10" y1="11" x2="10" y2="17" />
                      <line x1="14" y1="11" x2="14" y2="17" />
                    </svg>
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}

export default Dashboard
