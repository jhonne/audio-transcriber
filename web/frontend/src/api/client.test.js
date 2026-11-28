import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { getApiBase, api } from './client'

beforeEach(() => {
  localStorage.clear()
  vi.restoreAllMocks()
})
afterEach(() => {
  vi.unstubAllGlobals()
})

describe('getApiBase', () => {
  it('retorna /api quando não há backendUrl configurado', () => {
    expect(getApiBase()).toBe('/api')
  })

  it('prefixa com backendUrl das settings persistidas', () => {
    localStorage.setItem(
      'audio-transcriber-settings',
      JSON.stringify({ state: { backendUrl: 'http://host:8001' } })
    )
    expect(getApiBase()).toBe('http://host:8001/api')
  })

  it('remove barra final do backendUrl', () => {
    localStorage.setItem(
      'audio-transcriber-settings',
      JSON.stringify({ state: { backendUrl: 'http://host:8001/' } })
    )
    expect(getApiBase()).toBe('http://host:8001/api')
  })

  it('cai para /api quando o JSON das settings é inválido', () => {
    localStorage.setItem('audio-transcriber-settings', '{ não é json')
    expect(getApiBase()).toBe('/api')
  })
})

describe('api.listJobs', () => {
  it('faz GET em /api/jobs e retorna o JSON', async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => [{ id: 1 }],
    })
    vi.stubGlobal('fetch', fetchMock)

    const jobs = await api.listJobs()
    expect(jobs).toEqual([{ id: 1 }])
    expect(fetchMock).toHaveBeenCalledWith('/api/jobs', expect.any(Object))
  })

  it('lança Error com detail do backend em resposta não-ok', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({
      ok: false,
      status: 500,
      json: async () => ({ detail: 'erro interno' }),
    }))
    await expect(api.listJobs()).rejects.toThrow('erro interno')
  })

  it('usa fallback HTTP <status> quando corpo de erro não é JSON', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({
      ok: false,
      status: 503,
      json: async () => { throw new Error('not json') },
    }))
    await expect(api.listJobs()).rejects.toThrow('Request failed')
  })
})

describe('api.uploadFile', () => {
  it('envia FormData com file e opções via POST', async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ job_id: 42 }),
    })
    vi.stubGlobal('fetch', fetchMock)

    const file = new File(['data'], 'a.mp3', { type: 'audio/mpeg' })
    const res = await api.uploadFile(file, { language: 'pt', model: 'small' })

    expect(res).toEqual({ job_id: 42 })
    const [url, opts] = fetchMock.mock.calls[0]
    expect(url).toBe('/api/upload')
    expect(opts.method).toBe('POST')
    expect(opts.body).toBeInstanceOf(FormData)
    expect(opts.body.get('file')).toBe(file)
    expect(opts.body.get('language')).toBe('pt')
    expect(opts.body.get('model')).toBe('small')
  })
})
