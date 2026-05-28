# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

KnowledgeOS is a local-first AI-powered personal knowledge base with a browser-based terminal-style chat interface (CLI prompt: `vault ›`). The user points it at a local folder; a FastAPI backend watches the folder, auto-indexes files into ChromaDB, and a LangGraph agent handles all requests via a terminal UI.

**This is a portfolio project** — agentic LangGraph pipelines, multi-step RAG, real-time SSE file watching, and a polished terminal UI are the showcase elements.

---

## Planned Directory Layout

```
KnowledgeOS/
├── backend/
│   ├── main.py              # FastAPI app, router registration
│   ├── config.py            # KNOWLEDGE_BASE_ROOT and other settings
│   ├── services/
│   │   ├── agent.py         # LangGraph graph definition + streaming execution
│   │   ├── file_service.py  # pathlib wrapper: list, read, create, move
│   │   ├── indexer.py       # chunking, embedding, ChromaDB writes + metadata
│   │   ├── watcher.py       # watchdog thread → triggers indexer + SSE events
│   │   └── sse.py           # SSE connection manager + broadcast
│   ├── tools/               # LangGraph tool functions (one per tool)
│   │   ├── search.py        # search_knowledge_base
│   │   ├── files.py         # read_file, list_directory, create_file, create_folder, move_file
│   │   ├── todos.py         # append_todo
│   │   └── metadata.py      # get_file_metadata
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── App.tsx
│   │   ├── components/
│   │   │   ├── Terminal.tsx      # scrolling output pane + input
│   │   │   ├── MessageList.tsx   # renders all output entries
│   │   │   ├── FileCard.tsx      # rich file preview card
│   │   │   ├── StepIndicator.tsx # inline agent step (done/active/pending)
│   │   │   └── Notification.tsx  # SSE file drop banners + confirm dialog
│   │   ├── hooks/
│   │   │   ├── useSSE.ts         # SSE connection + file drop event handling
│   │   │   └── useChat.ts        # POST /chat, streaming token render, history
│   │   └── types.ts
│   ├── package.json
│   └── tailwind.config.ts
└── knowledge-base/          # user's actual notes folder (gitignored)
    └── .history/            # persistent session logs (Phase 5)
```

---

## Commands

### Backend
```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

Run a single test:
```bash
pytest tests/test_file_service.py -v
pytest tests/ -k "test_search" -v
```

### Frontend
```bash
cd frontend
npm install
npm run dev        # Vite dev server on :5173
npm run build
npm run lint
```

---

## Architecture: How a Request Flows

1. User types in the terminal → `useChat.ts` sends `POST /chat` with the message and a sliding window of the last 10 conversation turns.
2. FastAPI routes to `AgentService`, which initializes and runs the LangGraph graph.
3. **LangGraph loop:** `agent_node` (Claude decides which tool to call) → `tool_node` (executes the tool) → back to `agent_node` until Claude produces a final answer.
4. The final answer streams token-by-token via `FastAPI StreamingResponse`; the frontend renders tokens as they arrive.
5. **In parallel:** `WatcherService` (watchdog thread) detects any file changes → calls `IndexerService` to rechunk/re-embed → `SSEService` broadcasts a notification to all connected `GET /events` clients → `useSSE.ts` surfaces it as an inline terminal notification.

### LangGraph Agent (`services/agent.py`)
- Graph shape: `START → agent_node → tool_node (loop) → END`
- All tools are registered as LangGraph `ToolNode` functions; Claude selects them by name.
- Set a `max_iterations` cap (default 10) to prevent infinite loops.
- Tune the system prompt to prefer direct answers when context is sufficient — otherwise the agent over-calls tools on simple queries.

### Indexer (`services/indexer.py`)
- Chunks: ~500 tokens with 50-token overlap for `.md`/`.txt`; PyMuPDF extracts text from `.pdf`.
- Each chunk stored in ChromaDB with metadata: `filename`, `relative_path`, `extension`, `created_at`, `modified_at`, `word_count`, `read_time_minutes`, `summary` (Claude-generated at index time, 2-3 sentences), `keywords`.
- `get_file_metadata` tool reads this stored metadata — it does **not** re-read the file at query time.

### Multi-Step RAG Strategy
- Agent searches → if top results have low similarity score, it reformulates the query and searches again before giving up.
- Agent may call `read_file` on a full file if a chunk looks relevant but truncated.
- Final answer must include inline source citations (filename + excerpt).
- Fallback to Claude's general knowledge is allowed but must be clearly flagged.

---

## UI Design Tokens

The terminal UI uses a GitHub-dark-inspired palette — keep all components consistent with these:

| Token | Value | Usage |
|---|---|---|
| `bg-base` | `#0d1117` | terminal background |
| `bg-panel` | `#161b22` | titlebar, input bar, file cards |
| `border` | `#30363d` | all borders (0.5px) |
| `text-primary` | `#e6edf3` | commands, file names |
| `text-secondary` | `#8b949e` | response body, metadata |
| `green` | `#3fb950` | prompt, done steps, confirm buttons |
| `blue` | `#58a6ff` | active steps, file icons, source tags |
| `orange` | `#f0883e` | folder icons, confirm-action warnings |

Key UI behaviors:
- Command input is fixed at the bottom; output scrolls upward.
- Agent step indicators appear **inline** in the output stream (not a sidebar): green check = done, blue pulsing loader = active, grey = pending.
- File drop shows three sequential notifications: `new file detected` → `indexing... (progress bar)` → `indexed N chunks`.
- Destructive ops (e.g. `organize` moving files) must show a confirm/cancel dialog before executing.

---

## Key Constraints

- **Local-first:** no cloud sync, no auth. `KNOWLEDGE_BASE_ROOT` is a config value pointing to the user's local folder.
- **Supported file types:** `.md`, `.txt`, `.pdf` only.
- **Conversation context window:** frontend sends the last 10 turns with each `/chat` request; file op results (ls, open) are excluded — only AI Q&A turns count toward the window.
- **Embedding model:** `all-MiniLM-L6-v2` — small and fast, no GPU required. Cache embeddings aggressively.

## Development Phases

| Phase | Status | Scope |
|---|---|---|
| 1 | In Progress | FastAPI scaffold, FileService, REST endpoints for file ops |
| 2 | Planned | ChromaDB, chunking/embedding pipeline, watchdog watcher, SSE |
| 3 | Planned | LangGraph agent, all tools, multi-step RAG, streaming |
| 4 | Planned | React terminal UI, streaming render, step indicators, file cards |
| 5 | Planned | Persistent history (.jsonl), polish, README, demo |
