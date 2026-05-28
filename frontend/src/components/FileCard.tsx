import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import type { FileEntry } from '../types'

interface FileListProps {
  path: string
  entries: FileEntry[]
}

function formatDate(ts: string) {
  try {
    const d = new Date(ts)
    const now = new Date()
    const diffMs = now.getTime() - d.getTime()
    const diffH = diffMs / 3600000
    if (diffH < 1) return `${Math.round(diffMs / 60000)}m ago`
    if (diffH < 24) return `${Math.round(diffH)}h ago`
    if (diffH < 48) return 'yesterday'
    return d.toLocaleDateString()
  } catch {
    return ts
  }
}

function formatSize(bytes: number) {
  if (bytes < 1024) return `${bytes}B`
  return `${(bytes / 1024).toFixed(1)}KB`
}

export function FileList({ path, entries }: FileListProps) {
  return (
    <div className="pl-5 mt-1">
      <div className="grid grid-cols-2 gap-1.5 max-w-2xl">
        {entries.map((e) => (
          <div
            key={e.relative_path}
            className="flex items-center gap-2.5 px-3 py-2 rounded-lg border-[0.5px] border-[var(--color-border)] bg-[var(--color-panel)] cursor-default"
          >
            <span className={`text-base ${e.is_dir ? 'text-[var(--color-orange)]' : 'text-[var(--color-blue)]'}`}>
              {e.is_dir ? '📁' : '📄'}
            </span>
            <div className="flex-1 min-w-0">
              <div className="text-xs text-[var(--color-primary)] font-medium truncate">
                {e.name}{e.is_dir ? '/' : ''}
              </div>
              <div className="text-[11px] text-[var(--color-secondary)]">
                {e.is_dir
                  ? `${e.child_count ?? 0} files · modified ${formatDate(e.modified_at)}`
                  : `${formatSize(e.size)} · ${formatDate(e.modified_at)}`}
              </div>
            </div>
          </div>
        ))}
      </div>
      {entries.length === 0 && (
        <span className="text-[var(--color-secondary)] text-xs">(empty)</span>
      )}
    </div>
  )
}

interface FileContentProps {
  path: string
  content: string
}

export function FileContent({ path, content }: FileContentProps) {
  const wordCount = content.split(/\s+/).filter(Boolean).length
  const readTime = Math.max(1, Math.round(wordCount / 200))
  const name = path.split('/').pop() ?? path

  return (
    <div className="pl-5 mt-1 max-w-2xl">
      <div className="rounded-lg overflow-hidden border-[0.5px] border-[var(--color-border)] bg-[var(--color-panel)]">
        {/* Header */}
        <div className="flex items-center justify-between px-4 py-2.5 border-b border-[var(--color-border)]">
          <div className="flex items-center gap-2.5">
            <span className="text-[var(--color-blue)]">📄</span>
            <div>
              <div className="text-xs text-[var(--color-primary)] font-medium">{name}</div>
              <div className="text-[11px] text-[var(--color-secondary)]">~/{path}</div>
            </div>
          </div>
          <button
            onClick={() => navigator.clipboard.writeText(path)}
            className="text-[11px] text-[var(--color-secondary)] border-[0.5px] border-[var(--color-border)] rounded px-2 py-0.5 bg-[#21262d] hover:text-[var(--color-primary)] cursor-pointer"
          >
            copy path
          </button>
        </div>
        {/* Meta bar */}
        <div className="flex gap-4 px-4 py-1.5 border-b border-[var(--color-border)] text-[11px] text-[var(--color-secondary)]">
          <span>📝 {wordCount} words</span>
          <span>⏱ ~{readTime} min read</span>
        </div>
        {/* Content */}
        <div className="px-4 py-3 text-xs leading-relaxed max-h-64 overflow-y-auto md-content">
          <ReactMarkdown remarkPlugins={[remarkGfm]}>{content}</ReactMarkdown>
        </div>
      </div>
    </div>
  )
}
