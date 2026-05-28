from dataclasses import asdict

from langchain_core.tools import tool

from services.file_service import file_service


@tool
def read_file(path: str) -> str:
    """Read the full content of a file in the knowledge base.

    Use when a search chunk looks relevant but incomplete, or when the user asks to open/view a specific file.
    The path is relative to the knowledge base root, e.g. 'system-design/kafka-notes.md'.
    """
    try:
        return file_service.read_file(path)
    except FileNotFoundError:
        return f"Error: file not found: '{path}'"
    except IsADirectoryError:
        return f"Error: '{path}' is a directory — use list_directory instead"


@tool
def list_directory(path: str = "") -> list[dict]:
    """List files and folders at a given path in the knowledge base.

    Returns each entry's name, relative_path, whether it's a directory, size, and modification time.
    Use an empty path to list the knowledge base root.
    """
    try:
        entries = file_service.list_directory(path)
        return [asdict(e) for e in entries]
    except FileNotFoundError:
        return [{"error": f"Directory not found: '{path}'"}]


@tool
def create_file(path: str, content: str = "") -> dict:
    """Create a new file in the knowledge base with optional initial content.

    The path is relative to the knowledge base root. Parent directories are created automatically.
    Use this for 'create a note about X', 'make a file called Y', etc.
    """
    try:
        entry = file_service.create_file(path, content)
        return {"created": asdict(entry), "message": f"Created '{path}'"}
    except Exception as e:
        return {"error": str(e)}


@tool
def create_folder(path: str) -> dict:
    """Create a new folder (and any parent folders) in the knowledge base.

    Use this for 'create a folder for X', 'set up a directory called Y', etc.
    """
    try:
        entry = file_service.create_folder(path)
        return {"created": asdict(entry), "message": f"Created folder '{path}'"}
    except Exception as e:
        return {"error": str(e)}


@tool
def move_file(source_path: str, destination_path: str) -> dict:
    """Move a file to a new location within the knowledge base.

    Both paths are relative to the knowledge base root.
    Use this when organizing or restructuring files. Always confirm the plan with the user first.
    """
    try:
        entry = file_service.move_file(source_path, destination_path)
        return {"moved": asdict(entry), "message": f"Moved '{source_path}' → '{destination_path}'"}
    except FileNotFoundError as e:
        return {"error": str(e)}
    except Exception as e:
        return {"error": str(e)}
