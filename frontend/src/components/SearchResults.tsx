import type { SearchChunk } from '../types'

interface Props {
  query: string
  results: SearchChunk[]
}

function ScoreBadge({ score }: { score: number }) {
  const pct = Math.round(score * 100)
  const color =
    score >= 0.5
      ? 'bg-[#0d2818] text-[var(--color-green)] border-[#1a4731]'
      : score >= 0.3
      ? 'bg-[#1f2937] text-[var(--color-blue)] border-[#2d4a6e]'
      : 'bg-[var(--color-panel)] text-[var(--color-secondary)] border-[var(--color-border)]'

  return (
    <span className={`text-[10px] border-[0.5px] rounded px-1.5 py-0.5 font-medium ${color}`}>
      {pct}% match
    </span>
  )
}

export function SearchResults({ query, results }: Props) {
  if (results.length === 0) {
    return (
      <div className="pl-5 text-[var(--color-secondary)] text-xs">
        No results for <span className="text-[var(--color-primary)]">"{query}"</span>
      </div>
    )
  }

  return (
    <div className="pl-5 flex flex-col gap-2 max-w-2xl">
      <div className="text-[11px] text-[var(--color-secondary)]">
        {results.length} results for{' '}
        <span className="text-[var(--color-primary)]">"{query}"</span>
      </div>

      {results.map((r, i) => (
        <SearchCard key={i} chunk={r} />
      ))}
    </div>
  )
}

function SearchCard({ chunk }: { chunk: SearchChunk }) {
  const { metadata, content, similarity } = chunk
  const filename = metadata.filename ?? '—'
  const path = metadata.relative_path ?? filename
  const excerpt = content.replace(/#+\s+/g, '').replace(/\*\*/g, '').trim()

  return (
    <div className="rounded-lg border-[0.5px] border-[var(--color-border)] bg-[var(--color-panel)] overflow-hidden">
      {/* Header */}
      <div className="flex items-center gap-2 px-3.5 py-2 border-b border-[var(--color-border)]">
        <span className="text-[var(--color-blue)] text-sm">📄</span>
        <span className="text-[var(--color-primary)] text-xs font-medium flex-1 truncate">
          {filename}
        </span>
        <ScoreBadge score={similarity} />
      </div>

      {/* Path */}
      <div className="px-3.5 pt-1.5 text-[11px] text-[var(--color-secondary)]">
        ~/{path}
      </div>

      {/* Excerpt */}
      <div className="px-3.5 py-2 text-[12px] text-[var(--color-secondary)] leading-[1.6] line-clamp-3">
        {excerpt}
      </div>

      {/* Footer meta */}
      {(metadata.read_time_minutes || metadata.keywords) && (
        <div className="px-3.5 pb-2 flex gap-3 text-[11px] text-[var(--color-secondary)]">
          {metadata.read_time_minutes && (
            <span>⏱ ~{metadata.read_time_minutes} min read</span>
          )}
          {metadata.keywords && (
            <span className="truncate">
              🏷 {metadata.keywords.split(',').slice(0, 3).join(', ')}
            </span>
          )}
        </div>
      )}
    </div>
  )
}
