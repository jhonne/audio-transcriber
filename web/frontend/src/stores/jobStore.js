import { create } from 'zustand'

export const useJobStore = create((set, get) => ({
  jobs: [],
  loading: false,
  error: null,

  fetchJobs: async () => {
    set({ loading: true, error: null })
    try {
      const { api } = await import('../api/client')
      const jobs = await api.listJobs()
      set({ jobs, loading: false })
    } catch (err) {
      set({ error: err.message, loading: false })
    }
  },

  addJob: (job) => {
    const normalized = job.job_id && !job.id ? { ...job, id: job.job_id } : job
    set((state) => ({
      jobs: [normalized, ...state.jobs],
    }))
  },

  updateJob: (jobId, updates) => {
    set((state) => ({
      jobs: state.jobs.map((job) =>
        job.id === jobId ? { ...job, ...updates } : job
      ),
    }))
  },

  deleteJob: async (jobId) => {
    try {
      const { api } = await import('../api/client')
      await api.deleteJob(jobId)
      set((state) => ({
        jobs: state.jobs.filter((job) => job.id !== jobId),
      }))
    } catch (err) {
      set({ error: err.message })
      throw err
    }
  },

  // Computed
  getStats: () => {
    const { jobs } = get()
    const total = jobs.length
    const processing = jobs.filter((j) => j.status === 'processing').length
    const completed = jobs.filter((j) => j.status === 'completed').length
    const error = jobs.filter((j) => j.status === 'error').length
    const totalSize = jobs.reduce((sum, j) => sum + (j.file_size || 0), 0)
    return { total, processing, completed, error, totalSize }
  },
}))
