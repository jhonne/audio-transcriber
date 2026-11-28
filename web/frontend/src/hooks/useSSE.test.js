import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { renderHook } from '@testing-library/react'
import { useSSE } from './useSSE'

// EventSource não existe no jsdom — stub mínimo controlável.
class MockEventSource {
  static instances = []
  constructor(url) {
    this.url = url
    this.listeners = {}
    this.closed = false
    MockEventSource.instances.push(this)
  }
  addEventListener(type, cb) {
    this.listeners[type] = cb
  }
  emit(type, data) {
    this.listeners[type]?.({ data })
  }
  close() {
    this.closed = true
  }
}

beforeEach(() => {
  MockEventSource.instances = []
  vi.stubGlobal('EventSource', MockEventSource)
})
afterEach(() => {
  vi.unstubAllGlobals()
})

describe('useSSE', () => {
  it('não abre conexão quando enabled=false', () => {
    renderHook(() => useSSE(1, vi.fn(), vi.fn(), vi.fn(), false))
    expect(MockEventSource.instances).toHaveLength(0)
  })

  it('não abre conexão quando jobId é falsy', () => {
    renderHook(() => useSSE(null, vi.fn(), vi.fn(), vi.fn(), true))
    expect(MockEventSource.instances).toHaveLength(0)
  })

  it('abre EventSource no endpoint de stream do job', () => {
    renderHook(() => useSSE(42, vi.fn(), vi.fn(), vi.fn(), true))
    expect(MockEventSource.instances).toHaveLength(1)
    expect(MockEventSource.instances[0].url).toBe('/api/jobs/42/stream')
  })

  it('dispara onStatus com o payload parseado', () => {
    const onStatus = vi.fn()
    renderHook(() => useSSE(1, onStatus, vi.fn(), vi.fn(), true))
    MockEventSource.instances[0].emit('status', JSON.stringify({ job_id: 1, status: 'processing', progress: 30 }))
    expect(onStatus).toHaveBeenCalledWith({ job_id: 1, status: 'processing', progress: 30 })
  })

  it('dispara onDone e fecha a conexão no evento done', () => {
    const onDone = vi.fn()
    renderHook(() => useSSE(1, vi.fn(), onDone, vi.fn(), true))
    const es = MockEventSource.instances[0]
    es.emit('done', JSON.stringify({ job_id: 1, status: 'completed' }))
    expect(onDone).toHaveBeenCalledWith({ job_id: 1, status: 'completed' })
    expect(es.closed).toBe(true)
  })

  it('fecha a conexão ao desmontar', () => {
    const { unmount } = renderHook(() => useSSE(1, vi.fn(), vi.fn(), vi.fn(), true))
    const es = MockEventSource.instances[0]
    unmount()
    expect(es.closed).toBe(true)
  })
})
