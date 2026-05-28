from langchain_core.tools import tool

from services.indexer import indexer_service


@tool
def get_file_metadata(relative_path: str) -> dict:
    """Get metadata for a file: word count, estimated read time, summary, and keywords.

    The relative_path is relative to the knowledge base root, e.g. 'system-design/cap-theorem.md'.
    Use this when recommending reading order or assessing how deep a note is.
    Returns metadata stored at index time — does not re-read the file.
    """
    meta = indexer_service.get_file_metadata(relative_path)
    if meta is None:
        return {"error": f"No metadata found for '{relative_path}'. It may not be indexed yet."}
    return {
        "filename": meta.get("filename"),
        "relative_path": meta.get("relative_path"),
        "word_count": meta.get("word_count"),
        "read_time_minutes": meta.get("read_time_minutes"),
        "summary": meta.get("summary"),
        "keywords": meta.get("keywords"),
        "modified_at": meta.get("modified_at"),
    }
