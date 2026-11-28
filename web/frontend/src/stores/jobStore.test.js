import { describe, it, expect, beforeEach, vi } from 'vitest'
import { useJobStore } from './jobStore'

// jobStore importa '../api/client' dinamicamente dentro das actions.
vi.mock('../api/client', () => ({
  api: {
    listJobs: vi.fn(),
    deleteJob: vi.fn(),
  },
}))
const { api } = await import('../api/client')

beforeEach(() => {
  useJobStore.setState({ jobs: [], loading: false, error: null })
  vi.clearAllMocks()
})

describe('addJob', () => {
  it('normaliza job_id para id quando id ausente', () => {
    useJobStore.getState().addJob({ job_id: 7, filename: 'a.mp3' })
    expect(useJobStore.getState().jobs[0]).toMatchObject({ id: 7, job_id: 7 })
  })

  it('mantém id existente sem sobrescrever', () => {
    useJobStore.getState().addJob({ id: 3, job_id: 9 })
    expect(useJobStore.getState().jobs[0].id).toBe(3)
  })

  it('insere no topo (mais recente primeiro)', () => {
    const s = useJobStore.getState()
    s.addJob({ id: 1 })
    s.addJob({ id: 2 })
    expect(useJobStore.getState().jobs.map((j) => j.id)).toEqual([2, 1])
  })
})

describe('updateJob', () => {
  it('faz merge de updates no job correspondente', () => {
    useJobStore.setState({ jobs: [{ id: 1, status: 'queued' }, { id: 2, status: 'queued' }] })
    useJobStore.getState().updateJob(1, { status: 'completed', progress: 100 })
    const [a, b] = useJobStore.getState().jobs
    expect(a).toEqual({ id: 1, status: 'completed', progress: 100 })
    expect(b.status).toBe('queued')
  })

  it('é no-op quando id não existe', () => {
    useJobStore.setState({ jobs: [{ id: 1, status: 'queued' }] })
    useJobStore.getState().updateJob(99, { status: 'error' })
    expect(useJobStore.getState().jobs[0].status).toBe('queued')
  })
})

describe('getStats', () => {
  it('conta por status e soma file_size', () => {
    useJobStore.setState({
      jobs: [
        { id: 1, status: 'processing', file_size: 100 },
        { id: 2, status: 'completed', file_size: 200 },
        { id: 3, status: 'error' },
        { id: 4, status: 'completed', file_size: 50 },
      ],
    })
    expect(useJobStore.getState().getStats()).toEqual({
      total: 4, processing: 1, completed: 2, error: 1, totalSize: 350,
    })
  })

  it('zera tudo para lista vazia', () => {
    expect(useJobStore.getState().getStats()).toEqual({
      total: 0, processing: 0, completed: 0, error: 0, totalSize: 0,
    })
  })
})

describe('fetchJobs', () => {
  it('popula jobs e desliga loading em sucesso', async () => {
    api.listJobs.mockResolvedValue([{ id: 1 }])
    await useJobStore.getState().fetchJobs()
    const s = useJobStore.getState()
    expect(s.jobs).toEqual([{ id: 1 }])
    expect(s.loading).toBe(false)
    expect(s.error).toBeNull()
  })

  it('captura erro em error e desliga loading', async () => {
    api.listJobs.mockRejectedValue(new Error('boom'))
    await useJobStore.getState().fetchJobs()
    const s = useJobStore.getState()
    expect(s.error).toBe('boom')
    expect(s.loading).toBe(false)
  })
})

describe('deleteJob', () => {
  it('remove o job da lista em sucesso', async () => {
    api.deleteJob.mockResolvedValue({})
    useJobStore.setState({ jobs: [{ id: 1 }, { id: 2 }] })
    await useJobStore.getState().deleteJob(1)
    expect(useJobStore.getState().jobs.map((j) => j.id)).toEqual([2])
  })

  it('propaga erro e seta error sem remover', async () => {
    api.deleteJob.mockRejectedValue(new Error('falhou'))
    useJobStore.setState({ jobs: [{ id: 1 }] })
    await expect(useJobStore.getState().deleteJob(1)).rejects.toThrow('falhou')
    expect(useJobStore.getState().jobs).toHaveLength(1)
    expect(useJobStore.getState().error).toBe('falhou')
  })
})
