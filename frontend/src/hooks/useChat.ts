import { useCallback, useRef, useState } from 'react'
import type { AiResponseEntry, Entry, StepItem, Turn } from '../types'

function uid() {
  return Math.random().toString(36).slice(2)
}

export function useChat() {
  const [entries, setEntries] = useState<Entry[]>([])
  const [loading, setLoading] = useState(false)
  const historyRef = useRef<Turn[]>([])

  const appendEntry = useCallback((entry: Entry) => {
    setEntries((prev) => [...prev, entry])
  }, [])

  // Alias exposed to consumers that want to inject arbitrary entries (file results, SSE events, etc.)
  const addEntry = useCallback((entry: Entry) => {
    setEntries((prev) => [...prev, entry])
  }, [])

  const sendMessage = useCallback(async (text: string) => {
    if (loading) return

    // Echo the command
    appendEntry({ id: uid(), type: 'command', text })

    const isAiQuery = text.trim().startsWith('ask ') || text.trim().startsWith('?')
    const isSimpleCmd = !isAiQuery

    setLoading(true)

    try {
      const res = await fetch('/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          message: text,
          history: historyRef.current.slice(-10),
        }),
      })

      if (!res.ok || !res.body) {
        appendEntry({ id: uid(), type: 'error', text: `HTTP ${res.status}` })
        return
      }

      // Create a placeholder AI response entry we'll update as tokens stream in
      const responseId = uid()
      const placeholder: AiResponseEntry = {
        id: responseId,
        type: 'ai_response',
        text: '',
        streaming: true,
        steps: [],
      }
      appendEntry(placeholder)

      const reader = res.body.getReader()
      const decoder = new TextDecoder()
      let buf = ''
      let finalText = ''
      const stepsMap: Record<string, StepItem> = {}

      while (true) {
        const { done, value } = await reader.read()
        if (done) break
        buf += decoder.decode(value, { stream: true })
        const lines = buf.split('\n')
        buf = lines.pop() ?? ''

        for (const line of lines) {
          const raw = line.trim()
          if (!raw) continue
          try {
            const evt = JSON.parse(raw)

            if (evt.type === 'step') {
              const runId = evt.run_id ?? evt.text
              stepsMap[runId] = {
                run_id: runId,
                text: evt.text,
                status: evt.status,
                detail: evt.detail,
              }
              const steps = Object.values(stepsMap)
              setEntries((prev) =>
                prev.map((e) =>
                  e.id === responseId ? { ...e, steps } as AiResponseEntry : e
                )
              )
            } else if (evt.type === 'token') {
              finalText += evt.text
              const snapshot = finalText
              setEntries((prev) =>
                prev.map((e) =>
                  e.id === responseId ? { ...e, text: snapshot } as AiResponseEntry : e
                )
              )
            } else if (evt.type === 'done') {
              setEntries((prev) =>
                prev.map((e) =>
                  e.id === responseId ? { ...e, streaming: false } as AiResponseEntry : e
                )
              )
              // Only add Q&A turns (not pure file ops) to conversation history
              if (!isSimpleCmd) {
                historyRef.current = [
                  ...historyRef.current,
                  { role: 'user', content: text },
                  { role: 'assistant', content: finalText },
                ]
              }
            } else if (evt.type === 'error') {
              setEntries((prev) =>
                prev.map((e) =>
                  e.id === responseId
                    ? { ...e, text: `Error: ${evt.text}`, streaming: false } as AiResponseEntry
                    : e
                )
              )
            }
          } catch {
            // not JSON — ignore
          }
        }
      }
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : String(err)
      appendEntry({ id: uid(), type: 'error', text: msg })
    } finally {
      setLoading(false)
    }
  }, [loading, appendEntry])

  const clearEntries = useCallback(() => {
    setEntries([])
  }, [])

  return { entries, loading, sendMessage, addEntry, clearEntries }
}
