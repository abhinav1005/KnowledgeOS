from langchain_core.tools import tool

from services.file_service import file_service


@tool
def append_todo(item: str) -> dict:
    """Add a new todo item to the todos.md file in the knowledge base root.

    Use for requests like 'add a todo to review X', 'remind me to do Y', etc.
    The item will be appended as a Markdown checkbox: - [ ] {item}
    """
    try:
        file_service.append_todo(item)
        return {"added": item, "message": f"Added todo: '{item}'"}
    except Exception as e:
        return {"error": str(e)}
