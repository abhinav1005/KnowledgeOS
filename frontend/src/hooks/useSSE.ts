import { useEffect } from 'react'
import type { NotificationEntry } from '../types'

function uid() {
  return Math.random().toString(36).slice(2)
}

export function useSSE(onEvent: (entry: NotificationEntry) => void) { // narrows to NotificationEntry so callers can reuse addEntry
  useEffect(() => {
    let es: EventSource | null = null
    let retryTimeout: ReturnType<typeof setTimeout> | null = null
    let retryDelay = 3000

    function connect() {
      es = new EventSource('/events')

      es.onmessage = (e) => {
        try {
          const data = JSON.parse(e.data)
          if (!data.type || !data.filename) return
          onEvent({
            id: uid(),
            type: 'notification',
            event: data.type,
            filename: data.filename,
            chunks: data.chunks,
            detail: data.detail,
          })
        } catch {
          // ignore malformed events
        }
      }

      es.onerror = () => {
        es?.close()
        retryTimeout = setTimeout(() => {
          retryDelay = Math.min(retryDelay * 1.5, 30000)
          connect()
        }, retryDelay)
      }

      es.onopen = () => {
        retryDelay = 3000 // reset backoff on successful connection
      }
    }

    connect()
    return () => {
      es?.close()
      if (retryTimeout) clearTimeout(retryTimeout)
    }
  }, [onEvent])
}
