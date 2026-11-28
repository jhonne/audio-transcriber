import { useEffect, useRef, useCallback } from 'react'

const MAX_SSE_ERRORS = 3

export function useSSE(jobId, onStatus, onDone, onError, enabled = true) {
  const eventSourceRef = useRef(null)
  const errorCountRef = useRef(0)

  const connect = useCallback(() => {
    if (!jobId || !enabled) return

    // Close existing connection
    if (eventSourceRef.current) {
      eventSourceRef.current.close()
    }

    errorCountRef.current = 0
    const eventSource = new EventSource(`/api/jobs/${jobId}/stream`)
    eventSourceRef.current = eventSource

    eventSource.addEventListener('status', (event) => {
      try {
        const data = JSON.parse(event.data)
        onStatus?.(data)
      } catch (err) {
        console.error('SSE status parse error:', err)
      }
    })

    eventSource.addEventListener('done', (event) => {
      try {
        const data = JSON.parse(event.data)
        onDone?.(data)
        eventSource.close()
      } catch (err) {
        console.error('SSE done parse error:', err)
      }
    })

    eventSource.addEventListener('error', (event) => {
      const data = event.data || 'Connection error'
      onError?.(data)
      eventSource.close()
    })

    eventSource.onerror = () => {
      errorCountRef.current += 1
      if (errorCountRef.current >= MAX_SSE_ERRORS) {
        // Job likely deleted or server unreachable — stop reconnecting
        eventSource.close()
        eventSourceRef.current = null
        return
      }
      eventSource.close()
    }
  }, [jobId, onStatus, onDone, onError, enabled])

  useEffect(() => {
    connect()
    return () => {
      if (eventSourceRef.current) {
        eventSourceRef.current.close()
        eventSourceRef.current = null
      }
    }
  }, [connect])

  return {
    reconnect: connect,
  }
}
