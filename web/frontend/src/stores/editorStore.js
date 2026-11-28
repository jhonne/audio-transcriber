import { create } from 'zustand'
import { getApiBase } from '../api/client'

function formatTime(seconds) {
  const mins = Math.floor(seconds / 60)
  const secs = Math.floor(seconds % 60)
  return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`
}

export function segmentsToText(segments) {
  if (!segments || segments.length === 0) return ''
  return segments.map(seg => {
    const start = formatTime(seg.start)
    const speaker = seg.speaker || 'Unknown'
    const text = seg.text || ''
    return `[${start}] ${speaker}: ${text}`
  }).join('\n\n')
}

export function textToSegments(text) {
  if (!text) return []
  const blocks = text.split(/\n\n+/).filter(b => b.trim())
  return blocks.map(block => {
    const match = block.match(/^\[(\d+):(\d+)\]\s*(.+?):\s*(.+)$/s)
    if (match) {
      const mins = parseInt(match[1], 10)
      const secs = parseInt(match[2], 10)
      return {
        start: mins * 60 + secs,
        end: mins * 60 + secs + 1,
        speaker: match[3].trim(),
        text: match[4].trim(),
      }
    }
    return { text: block.trim() }
  })
}

export function getUniqueSpeakers(segments) {
  if (!segments || segments.length === 0) return ['Unknown']
  const speakers = [...new Set(segments.map(s => s.speaker).filter(Boolean))]
  return speakers.length > 0 ? speakers : ['Unknown']
}

export const useEditorStore = create((set, get) => ({
  jobId: null,
  transcript: null,
  segments: [],
  segmentOverrides: {},
  loading: false,
  error: null,
  editedText: '',
  analysisStatus: 'idle',
  analysisResult: null,
  analysisError: null,

  loadTranscript: async (jobId) => {
    set({ jobId, loading: true, error: null })
    try {
      const response = await fetch(`${getApiBase()}/jobs/${jobId}`)
      if (!response.ok) throw new Error('Failed to load transcript')
      const job = await response.json()

      let segments = []
      if (job.transcript) {
        try {
          segments = typeof job.transcript === 'string'
            ? JSON.parse(job.transcript)
            : job.transcript
        } catch {
          segments = [{ start: 0, end: 0, speaker: 'Unknown', text: job.transcript }]
        }
      }

      set({
        transcript: job.transcript,
        segments,
        editedText: segmentsToText(segments),
        analysisResult: job.analysis || null,
        analysisStatus: job.analysis ? 'done' : 'idle',
        loading: false,
      })
    } catch (err) {
      set({ error: err.message, loading: false })
    }
  },

  setEditedText: (text) => set({ editedText: text }),

  saveTranscript: async () => {
    const { jobId, editedText } = get()
    if (!jobId) return { error: 'No job loaded' }
    if (!editedText?.trim()) return { saved: true, count: 0 }

    try {
      const segments = textToSegments(editedText)
      const response = await fetch(`${getApiBase()}/jobs/${jobId}/transcript`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(segments),
      })
      if (!response.ok) {
        const err = await response.json().catch(() => ({ detail: 'Save failed' }))
        throw new Error(err.detail || 'Save failed')
      }
      return { saved: true, count: segments.length }
    } catch (err) {
      set({ error: err.message })
      return { error: err.message }
    }
  },

  analyzeTranscript: async (model) => {
    const { jobId } = get()
    if (!jobId) return

    set({ analysisStatus: 'analyzing', analysisError: null })
    try {
      const body = {}
      if (model) body.model = model
      const response = await fetch(`${getApiBase()}/jobs/${jobId}/analyze`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      })
      if (!response.ok) {
        const err = await response.json().catch(() => ({ detail: 'Analysis failed to start' }))
        throw new Error(err.detail || 'Analysis failed to start')
      }
      const poll = async () => {
        try {
          const job = await (await fetch(`${getApiBase()}/jobs/${jobId}`)).json()
          if (job.status === 'completed') {
            set({ analysisStatus: 'done', analysisResult: job.analysis })
          } else if (job.status === 'error') {
            set({ analysisStatus: 'error', analysisError: job.error_message || 'Analysis failed' })
          } else {
            setTimeout(poll, 2000)
          }
        } catch (e) {
          set({ analysisStatus: 'error', analysisError: e.message })
        }
      }
      poll()
    } catch (err) {
      set({ analysisStatus: 'error', analysisError: err.message })
    }
  },

  clearAnalysis: async () => {
    const { jobId } = get()
    if (!jobId) return
    await fetch(`${getApiBase()}/jobs/${jobId}/analysis`, { method: 'DELETE' })
    set({ analysisStatus: 'idle', analysisResult: null, analysisError: null })
  },

  updateSegmentSpeaker: (index, newSpeaker) => {
    const { segments, segmentOverrides } = get()
    const updated = [...segments]
    updated[index] = { ...updated[index], speaker: newSpeaker }
    const newOverrides = { ...segmentOverrides, [index]: { speaker: newSpeaker } }
    set({
      segments: updated,
      segmentOverrides: newOverrides,
      editedText: segmentsToText(updated),
    })
  },
}))