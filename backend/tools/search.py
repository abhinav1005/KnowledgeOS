from langchain_core.tools import tool

from services.indexer import indexer_service


@tool
def search_knowledge_base(query: str, k: int = 5) -> list[dict]:
    """Search the knowledge base for content relevant to a query.

    Returns chunks with their content, source filename, and similarity score (0-1).
    Use this for any question about what the user has written in their notes.
    If results are weak (similarity < 0.3), consider reformulating the query and searching again.
    """
    if indexer_service.collection_count() == 0:
        return [{"content": "The knowledge base is empty. No files have been indexed yet.", "metadata": {}, "similarity": 0}]
    return indexer_service.search(query, k=k)
