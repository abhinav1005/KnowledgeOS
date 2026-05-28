from __future__ import annotations

import hashlib
import os
import re
import time
from pathlib import Path
from typing import Any

import chromadb
import fitz  # PyMuPDF
from langchain_text_splitters import RecursiveCharacterTextSplitter

from config import get_settings

SUPPORTED_EXTENSIONS = {".md", ".txt", ".pdf", ".docx", ".csv", ".html", ".htm", ".pptx", ".epub"}
CHUNK_SIZE = 500
CHUNK_OVERLAP = 50
EMBEDDING_MODEL = "all-MiniLM-L6-v2"


def _get_embedding_fn():
    """Lazy-load the sentence-transformers embedding function for ChromaDB."""
    from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction
    return SentenceTransformerEmbeddingFunction(model_name=EMBEDDING_MODEL)


class IndexerService:
    def __init__(self) -> None:
        settings = get_settings()
        self.root: Path = settings.knowledge_base_root
        self.anthropic_api_key: str = settings.anthropic_api_key

        db_path = Path(__file__).parent.parent / ".chromadb"
        db_path.mkdir(exist_ok=True)
        self._client = chromadb.PersistentClient(path=str(db_path))
        self._ef = _get_embedding_fn()
        self._collection = self._client.get_or_create_collection(
            name="knowledge_base",
            embedding_function=self._ef,
            metadata={"hnsw:space": "cosine"},
        )
        self._splitter = RecursiveCharacterTextSplitter(
            chunk_size=CHUNK_SIZE,
            chunk_overlap=CHUNK_OVERLAP,
        )

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def index_file(self, abs_path: str | Path) -> int:
        """Chunk, embed, and store a file. Returns number of chunks indexed."""
        path = Path(abs_path)
        if path.suffix not in SUPPORTED_EXTENSIONS:
            return 0

        text = self._extract_text(path)
        if not text.strip():
            return 0

        chunks = self._splitter.split_text(text)
        if not chunks:
            return 0

        relative = str(path.relative_to(self.root))
        stat = path.stat()
        word_count = len(text.split())
        read_time = max(1, round(word_count / 200))
        summary = self._generate_summary(text, path.name)
        keywords = self._extract_keywords(text)

        # Remove stale chunks before re-indexing
        self.remove_file(path)

        ids, documents, metadatas = [], [], []
        for i, chunk in enumerate(chunks):
            chunk_id = f"{relative}::{i}"
            ids.append(chunk_id)
            documents.append(chunk)
            metadatas.append({
                "filename": path.name,
                "relative_path": relative,
                "extension": path.suffix,
                "created_at": stat.st_ctime,
                "modified_at": stat.st_mtime,
                "word_count": word_count,
                "read_time_minutes": read_time,
                "summary": summary,
                "keywords": ", ".join(keywords),
                "chunk_index": i,
                "chunk_total": len(chunks),
            })

        self._collection.add(ids=ids, documents=documents, metadatas=metadatas)
        return len(chunks)

    def remove_file(self, abs_path: str | Path) -> None:
        """Remove all chunks for a given file from the collection."""
        path = Path(abs_path)
        try:
            relative = str(path.relative_to(self.root))
        except ValueError:
            return
        results = self._collection.get(where={"relative_path": relative})
        if results["ids"]:
            self._collection.delete(ids=results["ids"])

    def search(self, query: str, k: int = 5) -> list[dict]:
        """Semantic search. Returns top-k chunks with their metadata and distance."""
        results = self._collection.query(
            query_texts=[query],
            n_results=min(k, self._collection.count() or 1),
            include=["documents", "metadatas", "distances"],
        )
        chunks = []
        for doc, meta, dist in zip(
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0],
        ):
            chunks.append({
                "content": doc,
                "metadata": meta,
                "similarity": round(1 - dist, 4),  # cosine distance → similarity
            })
        return chunks

    def get_file_metadata(self, relative_path: str) -> dict | None:
        """Return stored metadata for a file (no file I/O at query time)."""
        results = self._collection.get(
            where={"relative_path": relative_path},
            limit=1,
            include=["metadatas"],
        )
        if not results["metadatas"]:
            return None
        return results["metadatas"][0]

    def index_all(self) -> dict[str, int]:
        """Index every supported file under the knowledge base root. Returns {path: chunks}."""
        totals: dict[str, int] = {}
        for path in self.root.rglob("*"):
            if path.is_file() and path.suffix in SUPPORTED_EXTENSIONS:
                # Skip hidden directories (e.g. .history)
                if any(part.startswith(".") for part in path.parts):
                    continue
                n = self.index_file(path)
                if n:
                    totals[str(path.relative_to(self.root))] = n
        return totals

    def collection_count(self) -> int:
        return self._collection.count()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _extract_text(self, path: Path) -> str:
        ext = path.suffix.lower()
        try:
            if ext == ".pdf":
                doc = fitz.open(str(path))
                return "\n".join(page.get_text() for page in doc)

            if ext == ".docx":
                import docx
                d = docx.Document(str(path))
                return "\n".join(p.text for p in d.paragraphs if p.text.strip())

            if ext == ".csv":
                import csv
                rows = []
                with path.open(encoding="utf-8", errors="ignore") as f:
                    reader = csv.reader(f)
                    for row in reader:
                        rows.append(", ".join(row))
                return "\n".join(rows)

            if ext in {".html", ".htm"}:
                from bs4 import BeautifulSoup
                soup = BeautifulSoup(path.read_bytes(), "lxml")
                for tag in soup(["script", "style", "nav", "footer"]):
                    tag.decompose()
                return soup.get_text(separator="\n", strip=True)

            if ext == ".pptx":
                from pptx import Presentation
                prs = Presentation(str(path))
                lines = []
                for slide in prs.slides:
                    for shape in slide.shapes:
                        if hasattr(shape, "text") and shape.text.strip():
                            lines.append(shape.text)
                return "\n".join(lines)

            if ext == ".epub":
                import ebooklib
                from ebooklib import epub
                from bs4 import BeautifulSoup
                book = epub.read_epub(str(path), options={"ignore_ncx": True})
                parts = []
                for item in book.get_items_of_type(ebooklib.ITEM_DOCUMENT):
                    soup = BeautifulSoup(item.get_content(), "lxml")
                    parts.append(soup.get_text(separator="\n", strip=True))
                return "\n\n".join(parts)

        except Exception:
            return ""

        # .md, .txt and any other text formats
        return path.read_text(encoding="utf-8", errors="ignore")

    def _generate_summary(self, text: str, filename: str) -> str:
        """Call Claude to produce a 2-3 sentence summary. Falls back to first sentences."""
        if not self.anthropic_api_key:
            return self._fallback_summary(text)
        try:
            import anthropic
            client = anthropic.Anthropic(api_key=self.anthropic_api_key)
            excerpt = text[:3000]
            msg = client.messages.create(
                model="claude-haiku-4-5-20251001",
                max_tokens=120,
                messages=[{
                    "role": "user",
                    "content": (
                        f"Summarize this document ({filename}) in 2-3 sentences. "
                        f"Be specific about the main concepts covered.\n\n{excerpt}"
                    ),
                }],
            )
            return msg.content[0].text.strip()
        except Exception:
            return self._fallback_summary(text)

    def _fallback_summary(self, text: str) -> str:
        sentences = re.split(r"(?<=[.!?])\s+", text.strip())
        return " ".join(sentences[:3])

    def _extract_keywords(self, text: str, n: int = 5) -> list[str]:
        """Naive keyword extraction: most frequent non-stopword tokens."""
        stopwords = {
            "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for",
            "of", "with", "by", "from", "is", "are", "was", "were", "be", "been",
            "it", "this", "that", "as", "if", "when", "then", "so", "not", "no",
            "can", "will", "would", "should", "may", "might", "have", "has", "had",
            "do", "does", "did", "its", "their", "they", "we", "you", "i", "he",
            "she", "each", "all", "more", "than", "other", "into", "which", "also",
        }
        tokens = re.findall(r"\b[a-z][a-z\-]{2,}\b", text.lower())
        freq: dict[str, int] = {}
        for t in tokens:
            if t not in stopwords:
                freq[t] = freq.get(t, 0) + 1
        return sorted(freq, key=lambda k: -freq[k])[:n]


indexer_service = IndexerService()
