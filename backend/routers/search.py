from fastapi import APIRouter, HTTPException, Query

from services.indexer import indexer_service

router = APIRouter(tags=["search"])


@router.get("/search")
def search(q: str = Query(..., min_length=1), k: int = Query(default=5, ge=1, le=20)):
    if indexer_service.collection_count() == 0:
        return {"query": q, "results": [], "note": "Index is empty — drop files into your knowledge base folder."}
    results = indexer_service.search(q, k=k)
    return {"query": q, "results": results}


@router.post("/index")
def reindex_all():
    """Reindex every file in the knowledge base. Useful after first setup."""
    totals = indexer_service.index_all()
    total_chunks = sum(totals.values())
    return {"indexed_files": len(totals), "total_chunks": total_chunks, "details": totals}
