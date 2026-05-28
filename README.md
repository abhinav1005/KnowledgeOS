# KnowledgeOS

A local-first, AI-powered personal knowledge base with a browser-based terminal interface.

Point it at a folder of markdown files, PDFs, and text notes. Ask questions in natural language, get answers grounded in your own writing — with source citations. Drop a file into the folder and it auto-indexes in seconds.

```
vault › ask what are my notes on consistent hashing?

  ✓ search_knowledge_base("consistent hashing")     4 chunks found
  ✓ read_file("system-design/consistent-hashing.md") 194 words

Based on your notes, consistent hashing distributes keys across nodes
such that only K/N keys remap when a node is added or removed...
Sources: `consistent-hashing.md` `cap-theorem.md`
```

## Architecture

```
Browser (React terminal UI)
    │ fetch POST /chat (streaming)
    │ EventSource GET /events (SSE)
    ▼
FastAPI backend
    │
    ├── LangGraph agent loop
    │     agent_node (Claude) ──► tool_node ──► agent_node ...
    │     Tools: search, read_file, list_directory, create_file,
    │            create_folder, append_todo, move_file, get_file_metadata
    │
    ├── IndexerService
    │     sentence-transformers (all-MiniLM-L6-v2) → ChromaDB
    │
    └── WatcherService (watchdog)
          on_created/modified → index → SSE broadcast
          on_deleted → remove from index → SSE broadcast
```

## Setup

### 1. Backend

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# Edit .env: set VAULT_KNOWLEDGE_BASE_ROOT and ANTHROPIC_API_KEY

uvicorn main:app --reload --port 8000
```

On first run, open http://localhost:8000/docs and call `POST /index` to index your existing files.

### 2. Frontend

```bash
cd frontend
npm install
npm run dev   # starts at http://localhost:5173
```

### 3. Knowledge base

Set `VAULT_KNOWLEDGE_BASE_ROOT` in `backend/.env` to point at your notes folder (default: `../knowledge-base`). Supported file types: `.md`, `.txt`, `.pdf`.

## Terminal commands

| Command | Description |
|---|---|
| `ls [path]` | List files and folders |
| `open <path>` | Preview a file |
| `index` | Reindex all files manually |
| `history` | Show recent conversation history |
| `ask <question>` | Query the AI agent |
| anything else | Routed to the LangGraph agent |

## Environment variables

| Variable | Default | Description |
|---|---|---|
| `VAULT_KNOWLEDGE_BASE_ROOT` | `../knowledge-base` | Path to your notes folder |
| `ANTHROPIC_API_KEY` | — | Required for agent Q&A and file summaries |
