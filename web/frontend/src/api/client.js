function getBaseUrl() {
  try {
    const raw = localStorage.getItem('audio-transcriber-settings')
    if (raw) {
      const settings = JSON.parse(raw)
      if (settings.state?.backendUrl) {
        return settings.state.backendUrl.replace(/\/$/, '')
      }
    }
  } catch {
    // ignore parse errors
  }
  return ''
}

export function getApiBase() {
  const backendUrl = getBaseUrl()
  return backendUrl ? `${backendUrl}/api` : '/api'
}

async function request(endpoint, options = {}) {
  const API_BASE = getApiBase()
  const response = await fetch(`${API_BASE}${endpoint}`, {
    ...options,
    headers: {
      ...options.headers,
    },
  })

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Request failed' }))
    throw new Error(error.detail || `HTTP ${response.status}`)
  }

  return response.json()
}

export const api = {
  listJobs: () => request('/jobs'),
  getJob: (id) => request(`/jobs/${id}`),

  uploadFile: async (file, options = {}) => {
    const API_BASE = getApiBase()
    const formData = new FormData()
    formData.append('file', file)
    if (options.language) formData.append('language', options.language)
    if (options.model) formData.append('model', options.model)

    const response = await fetch(`${API_BASE}/upload`, {
      method: 'POST',
      body: formData,
    })

    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'Upload failed' }))
      throw new Error(error.detail || `HTTP ${response.status}`)
    }

    return response.json()
  },

  deleteJob: async (jobId) => {
    const API_BASE = getApiBase()
    const response = await fetch(`${API_BASE}/jobs/${jobId}`, {
      method: 'DELETE',
    })

    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'Delete failed' }))
      throw new Error(error.detail || `HTTP ${response.status}`)
    }

    return response.json()
  },

  exportTranscript: (jobId, format) => {
    const API_BASE = getApiBase()
    window.open(`${API_BASE}/export/${jobId}/${format}`, '_blank')
  },

  getOllamaModels: async () => {
    const API_BASE = getApiBase()
    const response = await fetch(`${API_BASE}/ollama/models`)
    if (!response.ok) throw new Error('Failed to fetch Ollama models')
    return response.json()
  },
}
