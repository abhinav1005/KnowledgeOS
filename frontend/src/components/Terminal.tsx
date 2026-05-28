import { useCallback, useEffect, useRef, useState } from 'react'
import type { Entry, NotificationEntry } from '../types'
import { useChat } from '../hooks/useChat'
import { useSSE } from '../hooks/useSSE'
import { MessageList } from './MessageList'

function uid() {
  return Math.random().toString(36).slice(2)
}

export function Terminal() {
  const [input, setInput] = useState('')
  const [cmdHistory, setCmdHistory] = useState<string[]>([])
  const [historyIdx, setHistoryIdx] = useState(-1)
  const inputRef = useRef<HTMLInputElement>(null)

  const { entries, loading, sendMessage, addEntry, clearEntries } = useChat()

  // Wire SSE notifications into the entry list
  const handleSSEEvent = useCallback(
    (event: NotificationEntry) => { addEntry(event) },
    [addEntry]
  )
  useSSE(handleSSEEvent)

  // Focus input on mount
  useEffect(() => { inputRef.current?.focus() }, [])

  // ------------------------------------------------------------------
  // Command routing
  // ------------------------------------------------------------------

  async function handleCommand(raw: string) {
    const cmd = raw.trim()
    if (!cmd) return

    setCmdHistory((h) => [cmd, ...h])
    setHistoryIdx(-1)
    setInput('')

    const parts = cmd.split(/\s+/)
    const verb = parts[0].toLowerCase()
    const rest = parts.slice(1).join(' ')

    // ls / list — handled client-side for speed
    if (verb === 'ls' || verb === 'list') {
      const path = rest || ''
      addEntry({ id: uid(), type: 'command', text: cmd })
      try {
        const res = await fetch(`/files?path=${encodeURIComponent(path)}`)
        const data = await res.json()
        addEntry({ id: uid(), type: 'file_list', path: data.path, entries: data.entries } satisfies Entry)
      } catch (e: unknown) {
        addEntry({ id: uid(), type: 'error', text: String(e) } satisfies Entry)
      }
      return
    }

    // open / cat — handled client-side for speed
    if (verb === 'open' || verb === 'cat') {
      const path = rest
      addEntry({ id: uid(), type: 'command', text: cmd })
      if (!path) {
        addEntry({ id: uid(), type: 'error', text: 'usage: open <path>' } satisfies Entry)
        return
      }
      try {
        const res = await fetch(`/files/${path}`)
        if (!res.ok) throw new Error(`not found: ${path}`)
        const data = await res.json()
        addEntry({ id: uid(), type: 'file_content', path: data.path, content: data.content } satisfies Entry)
      } catch (e: unknown) {
        addEntry({ id: uid(), type: 'error', text: String(e) } satisfies Entry)
      }
      return
    }

    // clear — wipe the output pane
    if (verb === 'clear') {
      clearEntries()
      return
    }

    // search — direct semantic search, no agent
    if (verb === 'search') {
      addEntry({ id: uid(), type: 'command', text: cmd })
      if (!rest) {
        addEntry({ id: uid(), type: 'error', text: 'usage: search <query>' } satisfies Entry)
        return
      }
      try {
        const res = await fetch(`/search?q=${encodeURIComponent(rest)}&k=5`)
        const data = await res.json()
        addEntry({ id: uid(), type: 'search_results', query: rest, results: data.results } satisfies Entry)
      } catch (e: unknown) {
        addEntry({ id: uid(), type: 'error', text: String(e) } satisfies Entry)
      }
      return
    }

    // history — show recent session history
    if (verb === 'history') {
      addEntry({ id: uid(), type: 'command', text: cmd })
      try {
        const res = await fetch('/history')
        const data = await res.json()
        const lines = (data.entries as Array<{role: string; content: string; timestamp: string}>)
          .map((e) => `[${e.timestamp.slice(0, 16)}] ${e.role}: ${e.content.slice(0, 80)}`)
          .join('\n')
        addEntry({ id: uid(), type: 'ai_response', text: lines || '(no history yet)', streaming: false, steps: [] } satisfies Entry)
      } catch (e: unknown) {
        addEntry({ id: uid(), type: 'error', text: String(e) } satisfies Entry)
      }
      return
    }

    // index — trigger full reindex
    if (verb === 'index') {
      addEntry({ id: uid(), type: 'command', text: cmd })
      addEntry({ id: uid(), type: 'notification', event: 'indexing', filename: 'all files' })
      try {
        const res = await fetch('/index', { method: 'POST' })
        const data = await res.json()
        addEntry({ id: uid(), type: 'notification', event: 'indexed', filename: `${data.indexed_files} files`, chunks: data.total_chunks } satisfies Entry)
      } catch (e: unknown) {
        addEntry({ id: uid(), type: 'error', text: String(e) } satisfies Entry)
      }
      return
    }

    // Everything else → LangGraph agent
    await sendMessage(cmd)
  }

  // ------------------------------------------------------------------
  // Keyboard handling
  // ------------------------------------------------------------------

  function onKeyDown(e: React.KeyboardEvent<HTMLInputElement>) {
    if (e.key === 'Enter') {
      handleCommand(input)
    } else if (e.key === 'ArrowUp') {
      e.preventDefault()
      const next = Math.min(historyIdx + 1, cmdHistory.length - 1)
      setHistoryIdx(next)
      setInput(cmdHistory[next] ?? '')
    } else if (e.key === 'ArrowDown') {
      e.preventDefault()
      const next = Math.max(historyIdx - 1, -1)
      setHistoryIdx(next)
      setInput(next === -1 ? '' : (cmdHistory[next] ?? ''))
    }
  }

  return (
    <div
      className="flex flex-col h-screen bg-[var(--color-base)]"
      onClick={() => inputRef.current?.focus()}
    >
      {/* Title bar */}
      <div className="flex items-center gap-2 px-4 py-2.5 bg-[var(--color-panel)] border-b border-[0.5px] border-[var(--color-border)] shrink-0">
        <div className="w-3 h-3 rounded-full bg-[#ff5f56]" />
        <div className="w-3 h-3 rounded-full bg-[#ffbd2e]" />
        <div className="w-3 h-3 rounded-full bg-[#27c93f]" />
        <span className="text-[var(--color-secondary)] text-xs ml-2 tracking-wide">vault — ~/knowledge-base</span>
      </div>

      {/* Output pane */}
      <MessageList entries={entries} />

      {/* Input bar */}
      <div className="flex items-center gap-2.5 px-4 py-3 bg-[var(--color-panel)] border-t border-[0.5px] border-[var(--color-border)] shrink-0">
        <span className="text-[var(--color-green)] text-[13px] font-medium shrink-0">vault ›</span>
        <div className="flex-1 flex items-center gap-1">
          <input
            ref={inputRef}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={onKeyDown}
            placeholder={loading ? 'thinking...' : 'type a command or ask anything...'}
            disabled={loading}
            className="flex-1 bg-transparent border-none outline-none text-[var(--color-primary)] text-[13px] font-mono placeholder:text-[var(--color-border)] disabled:opacity-60"
          />
          {!loading && (
            <span className="w-2 h-3.5 bg-[var(--color-green)] shrink-0 animate-[blink_1s_step-end_infinite]" />
          )}
        </div>
      </div>
    </div>
  )
}
