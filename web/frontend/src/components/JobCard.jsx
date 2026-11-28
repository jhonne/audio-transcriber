import { useSSE } from '../hooks/useSSE'
import { Link } from 'react-router-dom'
import { useJobStore } from '../stores/jobStore'
import '../styles/progress.css'

function JobCard({ job }) {
  const { deleteJob, updateJob } = useJobStore()

  const handleStatus = (data) => {
    updateJob(data.job_id, { status: data.status, progress: data.progress })
  }

  const handleDone = (data) => {
    updateJob(data.job_id, { status: data.status })
  }

  const handleError = (error) => {
    console.error('SSE error for job', job.id, error)
  }

  // Only connect SSE for active jobs
  const shouldConnect = job.status === 'queued' || job.status === 'processing'

  useSSE(job.id, handleStatus, handleDone, handleError, shouldConnect)

  const handleDelete = async () => {
    if (!confirm(`Delete job "${job.original_filename || job.filename}"?`)) return
    try {
      await deleteJob(job.id)
    } catch (err) {
      alert('Failed to delete job: ' + err.message)
    }
  }

  const statusColor = (status) => {
    switch (status) {
      case 'queued': return 'var(--color-queued)'
      case 'processing': return 'var(--color-processing)'
      case 'completed': return 'var(--color-completed)'
      case 'error': return 'var(--color-error)'
      default: return 'var(--color-text)'
    }
  }

  return (
    <div className={`job-card status-${job.status}`}>
      <div className="job-card-header">
        <span className="job-id">#{job.id}</span>
        <span className="job-name">{job.original_filename || job.filename}</span>
        <span className={`status-badge status-${job.status}`}>
          {job.status}
        </span>
      </div>
      <div className="job-card-progress">
        <div className="progress-bar">
          <div
            className="progress-fill animate-progress"
            style={{ width: `${job.progress || 0}%` }}
          />
        </div>
        <span className="progress-text">{job.progress || 0}%</span>
      </div>
      <div className="job-card-actions">
        {job.status === 'completed' && (
          <Link to={`/editor?job=${job.id}`} className="btn-primary btn-sm">
            Edit Transcript
          </Link>
        )}
        <button onClick={handleDelete} className="btn-icon btn-icon-danger" title="Delete job">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <polyline points="3 6 5 6 21 6" />
            <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" />
            <line x1="10" y1="11" x2="10" y2="17" />
            <line x1="14" y1="11" x2="14" y2="17" />
          </svg>
        </button>
      </div>
      {job.status === 'error' && job.error_message && (
        <div className="job-card-error">
          {job.error_message}
        </div>
      )}
    </div>
  )
}

export default JobCard
