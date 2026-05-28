import type { NotificationEntry } from '../types'

interface Props {
  entry: NotificationEntry
}

export function Notification({ entry }: Props) {
  const { event, filename, chunks, detail } = entry

  if (event === 'detected') {
    return (
      <div className="rounded-lg overflow-hidden border-[0.5px] border-[#2d4a6e] bg-[#1a1f29] text-xs">
        <div className="flex items-center gap-2.5 px-3.5 py-2.5">
          <span className="text-[var(--color-blue)]">⚡</span>
          <span className="text-[var(--color-blue)] font-medium">new file detected</span>
          <span className="text-[var(--color-secondary)] ml-auto">just now</span>
        </div>
        <div className="px-3.5 pb-2.5 pt-0 text-[var(--color-secondary)] border-t border-[#21262d]">
          {filename} dropped into knowledge base
        </div>
      </div>
    )
  }

  if (event === 'indexing') {
    return (
      <div className="rounded-lg overflow-hidden border-[0.5px] border-[#2d4a6e] bg-[#1a1f29] text-xs">
        <div className="flex items-center gap-2.5 px-3.5 py-2.5">
          <span className="text-[var(--color-blue)] animate-spin inline-block">⟳</span>
          <span className="text-[var(--color-blue)] font-medium">indexing...</span>
          <span className="text-[var(--color-secondary)] ml-auto">extracting text</span>
        </div>
        <div className="mx-3.5 mb-2.5 h-[3px] bg-[#21262d] rounded overflow-hidden">
          <div className="h-full bg-[var(--color-blue)] rounded animate-[progress_1.5s_ease_infinite]" />
        </div>
      </div>
    )
  }

  if (event === 'indexed') {
    return (
      <div className="rounded-lg overflow-hidden border-[0.5px] border-[#1a4731] bg-[#0d2818] text-xs">
        <div className="flex items-center gap-2.5 px-3.5 py-2.5">
          <span className="text-[var(--color-green)]">✓</span>
          <span className="text-[var(--color-green)] font-medium">indexed {filename}</span>
          <span className="text-[var(--color-secondary)] ml-auto">{chunks} chunks · ready</span>
        </div>
        <div className="px-3.5 pb-2.5 border-t border-[#21262d] text-[var(--color-secondary)] pt-1.5">
          now searchable — try: ask what does {filename} cover?
        </div>
      </div>
    )
  }

  if (event === 'deleted') {
    return (
      <div className="rounded-lg overflow-hidden border-[0.5px] border-[#30363d] bg-[#161b22] text-xs">
        <div className="flex items-center gap-2.5 px-3.5 py-2.5">
          <span className="text-[var(--color-secondary)]">✗</span>
          <span className="text-[var(--color-secondary)]">removed {filename} from index</span>
        </div>
      </div>
    )
  }

  if (event === 'error') {
    return (
      <div className="rounded-lg overflow-hidden border-[0.5px] border-[var(--color-red)]/30 bg-[#1a0d0d] text-xs">
        <div className="flex items-center gap-2.5 px-3.5 py-2.5">
          <span className="text-[var(--color-red)]">✗</span>
          <span className="text-[var(--color-red)]">failed to index {filename}</span>
          {detail && <span className="text-[var(--color-secondary)] ml-2">{detail}</span>}
        </div>
      </div>
    )
  }

  return null
}
