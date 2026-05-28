import { useEffect, useRef } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { FileContent, FileList } from './FileCard'
import { Notification } from './Notification'
import { SearchResults } from './SearchResults'
import { StepIndicator } from './StepIndicator'
import type { Entry } from '../types'

interface Props {
  entries: Entry[]
}

export function MessageList({ entries }: Props) {
  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [entries])

  return (
    <div className="flex-1 overflow-y-auto px-5 py-5 flex flex-col gap-3">
      {entries.map((entry) => (
        <EntryRow key={entry.id} entry={entry} />
      ))}
      <div ref={bottomRef} />
    </div>
  )
}

function EntryRow({ entry }: { entry: Entry }) {
  switch (entry.type) {
    case 'command':
      return (
        <div className="flex items-center gap-2">
          <span className="text-[var(--color-green)] text-[13px] font-medium">vault ›</span>
          <span className="text-[var(--color-primary)] text-[13px]">{entry.text}</span>
        </div>
      )

    case 'ai_response':
      return (
        <div className="flex flex-col gap-1">
          <StepIndicator steps={entry.steps} />
          {(entry.text || entry.streaming) && (
            <div className="pl-5">
              <div className="text-[13px] text-[var(--color-secondary)] leading-[1.7] md-content">
                <ReactMarkdown remarkPlugins={[remarkGfm]}>{entry.text}</ReactMarkdown>
                {entry.streaming && entry.text === '' && (
                  <span className="inline-block w-2 h-3.5 bg-[var(--color-green)] animate-[blink_1s_step-end_infinite] align-[-2px]" />
                )}
              </div>
            </div>
          )}
        </div>
      )

    case 'file_list':
      return <FileList path={entry.path} entries={entry.entries} />

    case 'file_content':
      return <FileContent path={entry.path} content={entry.content} />

    case 'search_results':
      return <SearchResults query={entry.query} results={entry.results} />

    case 'notification':
      return (
        <div className="pl-5">
          <div className="text-[11px] text-[var(--color-secondary)] mb-1 tracking-wide">— system —</div>
          <Notification entry={entry} />
        </div>
      )

    case 'divider':
      return <div className="h-[0.5px] bg-[var(--color-border)] my-1" />

    case 'error':
      return (
        <div className="pl-5 text-[13px] text-[var(--color-red)]">
          error: {entry.text}
        </div>
      )

    default:
      return null
  }
}
