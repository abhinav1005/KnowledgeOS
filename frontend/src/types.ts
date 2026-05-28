export interface FileEntry {
  name: string
  relative_path: string
  is_dir: boolean
  size: number
  modified_at: string
  child_count: number | null
}

export interface SearchChunk {
  content: string
  metadata: {
    filename: string
    relative_path: string
    word_count: number
    read_time_minutes: number
    summary: string
    keywords: string
  }
  similarity: number
}

// ------------------------------------------------------------------
// Terminal entry types (the scrollable output pane)
// ------------------------------------------------------------------

export type EntryType =
  | 'command'
  | 'ai_response'
  | 'file_list'
  | 'file_content'
  | 'search_results'
  | 'step'
  | 'notification'
  | 'divider'
  | 'error'

export interface CommandEntry {
  id: string
  type: 'command'
  text: string
}

export interface AiResponseEntry {
  id: string
  type: 'ai_response'
  text: string          // accumulated markdown text
  streaming: boolean
  steps: StepItem[]
}

export interface StepItem {
  run_id: string
  text: string          // tool call label
  status: 'running' | 'done' | 'error'
  detail?: string
}

export interface FileListEntry {
  id: string
  type: 'file_list'
  path: string
  entries: FileEntry[]
}

export interface FileContentEntry {
  id: string
  type: 'file_content'
  path: string
  content: string
}

export interface SearchResultsEntry {
  id: string
  type: 'search_results'
  query: string
  results: SearchChunk[]
}

export interface NotificationEntry {
  id: string
  type: 'notification'
  event: 'detected' | 'indexing' | 'indexed' | 'deleted' | 'error'
  filename: string
  chunks?: number
  detail?: string
}

export interface DividerEntry {
  id: string
  type: 'divider'
}

export interface ErrorEntry {
  id: string
  type: 'error'
  text: string
}

export type Entry =
  | CommandEntry
  | AiResponseEntry
  | FileListEntry
  | FileContentEntry
  | SearchResultsEntry
  | NotificationEntry
  | DividerEntry
  | ErrorEntry

// ------------------------------------------------------------------
// Chat conversation history (sent to /chat)
// ------------------------------------------------------------------

export interface Turn {
  role: 'user' | 'assistant'
  content: string
}
