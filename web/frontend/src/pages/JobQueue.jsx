import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { useJobStore } from '../stores/jobStore'
import JobCard from '../components/JobCard'
import '../styles/progress.css'

function JobQueue() {
  const { jobs, fetchJobs } = useJobStore()
  const [initialized, setInitialized] = useState(false)

  useEffect(() => {
    // Initial fetch only - no polling
    // SSE handles live updates via JobCard components
    if (!initialized) {
      fetchJobs()
      setInitialized(true)
    }
  }, [initialized, fetchJobs])

  // No setInterval - SSE via JobCard handles real-time updates

  const activeJobs = jobs.filter(j => j.status === 'queued' || j.status === 'processing')
  const completedJobs = jobs.filter(j => j.status === 'completed' || j.status === 'error')

  return (
    <div className="page job-queue">
      <h1>Job Queue</h1>
      <div className="queue-controls">
        <button onClick={fetchJobs} className="btn-secondary">
          Refresh
        </button>
      </div>

      {jobs.length === 0 ? (
        <p className="empty">No jobs. <Link to="/upload">Upload</Link> a file to start.</p>
      ) : (
        <>
          {activeJobs.length > 0 && (
            <div className="queue-section">
              <h2>Active ({activeJobs.length})</h2>
              <div className="job-list">
                {activeJobs.map(job => (
                  <JobCard key={job.id} job={job} />
                ))}
              </div>
            </div>
          )}
          {completedJobs.length > 0 && (
            <div className="queue-section">
              <h2>Completed ({completedJobs.length})</h2>
              <div className="job-list">
                {completedJobs.map(job => (
                  <JobCard key={job.id} job={job} />
                ))}
              </div>
            </div>
          )}
        </>
      )}
    </div>
  )
}

export default JobQueue