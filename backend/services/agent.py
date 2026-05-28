from __future__ import annotations

import asyncio
import json
from typing import Any, AsyncGenerator

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import (
    AIMessage,
    AIMessageChunk,
    BaseMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import MessagesState
from langgraph.prebuilt import ToolNode

from config import get_settings
from tools.files import create_file, create_folder, list_directory, move_file, read_file
from tools.metadata import get_file_metadata
from tools.search import search_knowledge_base
from tools.todos import append_todo

TOOLS = [
    search_knowledge_base,
    read_file,
    list_directory,
    create_file,
    create_folder,
    append_todo,
    move_file,
    get_file_metadata,
]

SYSTEM_PROMPT = """You are Vault, an AI assistant for a personal knowledge base stored as local files.
The user interacts with you through a terminal interface. Be concise and developer-friendly.

## Your tool suite
- search_knowledge_base: semantic search across all indexed notes
- read_file: read the full content of a specific file
- list_directory: list files/folders at a path (empty path = root)
- create_file, create_folder: create new notes or folders
- append_todo: add an item to todos.md
- move_file: move/reorganize files
- get_file_metadata: word count, read time, summary, keywords for a file

## Behavioral rules

**For simple commands** (ls, open, list): resolve in one tool call. Don't over-explain.

**For Q&A**: always search first. If similarity scores are all below 0.3, reformulate the query
and search again before giving up. If a chunk looks relevant but cut off, call read_file for the full content.
Always cite the source filename(s) inline in your answer using backtick notation, e.g. `kafka-notes.md`.

**For learning path queries** ('which files should I read to learn X?'):
search for the topic, call get_file_metadata on the relevant files, then return an ordered reading list
with a one-line description and estimated read time for each file.
Also note any gaps ('you have notes on X but nothing on Y').

**For creation requests**: plan the structure, then execute. Briefly confirm what was created and why.

**For destructive/multi-file operations** (moving multiple files, reorganizing folders):
describe your plan first in the response (what will move where) and wait for confirmation.
Do NOT execute moves unless the user has explicitly confirmed.

**If no relevant notes found**: say so clearly. You may answer from general knowledge but label it
as such: "(from general knowledge, not your notes)".

Keep responses tight — this is a terminal, not a chat app."""


def _build_graph():
    settings = get_settings()
    llm = ChatAnthropic(
        model="claude-sonnet-4-6",
        api_key=settings.anthropic_api_key,
        streaming=True,
    ).bind_tools(TOOLS)

    tool_node = ToolNode(TOOLS)

    async def agent_node(state: MessagesState, config):
        messages = state["messages"]
        if not messages or not isinstance(messages[0], SystemMessage):
            messages = [SystemMessage(content=SYSTEM_PROMPT)] + messages
        response = await llm.ainvoke(messages, config)
        return {"messages": [response]}

    def should_continue(state: MessagesState):
        last = state["messages"][-1]
        if isinstance(last, AIMessage) and last.tool_calls:
            return "tools"
        return END

    graph = StateGraph(MessagesState)
    graph.add_node("agent", agent_node)
    graph.add_node("tools", tool_node)
    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", should_continue, {"tools": "tools", END: END})
    graph.add_edge("tools", "agent")
    return graph.compile()


_graph = _build_graph()


async def stream_response(
    message: str,
    history: list[dict],
) -> AsyncGenerator[str, None]:
    """
    Stream agent events as newline-delimited JSON lines.

    {"type": "step",  "text": "search_knowledge_base(...)", "status": "running", "run_id": "..."}
    {"type": "step",  "text": "search_knowledge_base",      "status": "done", "detail": "...", "run_id": "..."}
    {"type": "token", "text": "<token>"}
    {"type": "done"}
    {"type": "error", "text": "<message>"}
    """
    messages: list[BaseMessage] = []
    for turn in history:
        role = turn.get("role", "")
        content = turn.get("content", "")
        if role == "user":
            messages.append(HumanMessage(content=content))
        elif role == "assistant":
            messages.append(AIMessage(content=content))
    messages.append(HumanMessage(content=message))

    queue: asyncio.Queue = asyncio.Queue()
    final_text_parts: list[str] = []
    # track which tool call IDs we've already emitted a "running" step for
    emitted_running: set[str] = set()

    async def run_graph() -> None:
        try:
            async for stream_mode, data in _graph.astream(
                {"messages": messages},
                stream_mode=["messages", "updates"],
                config={"recursion_limit": 20},
            ):
                if stream_mode == "messages":
                    # data is (chunk, metadata)
                    chunk, _meta = data
                    if isinstance(chunk, AIMessageChunk) and not chunk.tool_call_chunks:
                        text = _extract_text(chunk.content)
                        if text:
                            await queue.put({"type": "token", "text": text})

                elif stream_mode == "updates":
                    # data is {"node_name": {"messages": [...]}}
                    for node_name, node_data in data.items():
                        msgs = node_data.get("messages", []) if isinstance(node_data, dict) else []

                        if node_name == "agent":
                            # Emit "running" steps for tool calls decided by the agent
                            for msg in msgs:
                                if isinstance(msg, AIMessage) and msg.tool_calls:
                                    for tc in msg.tool_calls:
                                        call_id = tc.get("id") or tc.get("name") or "tool"
                                        if call_id not in emitted_running:
                                            emitted_running.add(call_id)
                                            args = json.dumps(tc.get("args", {}))
                                            if len(args) > 60:
                                                args = args[:60] + "…"
                                            await queue.put({
                                                "type": "step",
                                                "run_id": call_id,
                                                "text": f"{tc.get('name', 'tool')}({args})",
                                                "status": "running",
                                            })

                        elif node_name == "tools":
                            # Emit "done" steps for completed tool calls
                            for msg in msgs:
                                if isinstance(msg, ToolMessage):
                                    detail = _summarize_output(msg.name or "", msg.content)
                                    await queue.put({
                                        "type": "step",
                                        "run_id": msg.tool_call_id or msg.name or "tool",
                                        "text": msg.name or "tool",
                                        "status": "done",
                                        "detail": detail,
                                    })

        except Exception as exc:
            await queue.put({"type": "error", "text": str(exc)})
        finally:
            await queue.put(None)  # sentinel

    task = asyncio.create_task(run_graph())

    try:
        while True:
            item = await queue.get()
            if item is None:
                break
            if item.get("type") == "token":
                final_text_parts.append(item["text"])
            yield json.dumps(item) + "\n"
        yield json.dumps({"type": "done"}) + "\n"
    except Exception as exc:
        yield json.dumps({"type": "error", "text": str(exc)}) + "\n"
    finally:
        await task

    # Persist to session history
    try:
        from services.history import history_service
        history_service.append("user", message)
        if final_text_parts:
            history_service.append("assistant", "".join(final_text_parts))
    except Exception:
        pass


def _extract_text(content: Any) -> str:
    """Extract plain text from a content value that may be a str or a list of content blocks."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(
            block.get("text", "")
            for block in content
            if isinstance(block, dict) and block.get("type") == "text"
        )
    return ""


def _summarize_output(tool_name: str, output: Any) -> str:
    if isinstance(output, list):
        if tool_name == "search_knowledge_base":
            return f"{len(output)} chunks found"
        if tool_name == "list_directory":
            return f"{len(output)} entries"
        return f"{len(output)} results"
    if isinstance(output, dict):
        if "error" in output:
            return f"error: {str(output['error'])[:60]}"
        if "message" in output:
            return str(output["message"])[:60]
        if "word_count" in output:
            return f"{output['word_count']} words · {output['read_time_minutes']} min read"
    if isinstance(output, str):
        # Tool returns JSON string in LangGraph — try to parse for a better summary
        try:
            parsed = json.loads(output)
            return _summarize_output(tool_name, parsed)
        except Exception:
            lines = output.strip().split("\n")
            return f"{len(lines)} lines"
    return "done"
