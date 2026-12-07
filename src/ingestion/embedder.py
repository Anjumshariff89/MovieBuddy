"""Phase 3: Embed 3,000 title chunks with FastEmbed (BAAI/bge-small-en-v1.5) and persist in ChromaDB."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import chromadb
from fastembed import TextEmbedding

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
DEFAULT_CHUNKS_PATH = ROOT_DIR / "Data" / "processed" / "chunks.json"
DEFAULT_CHROMA_DIR = ROOT_DIR / "Data" / "chroma"
COLLECTION_NAME = "movie_buddy_titles"
EMBEDDING_MODEL = "BAAI/bge-small-en-v1.5"


def get_embedder(model_name: str = EMBEDDING_MODEL) -> TextEmbedding:
    """Initialize local CPU FastEmbed model (ONNX, no PyTorch)."""
    return TextEmbedding(model_name=model_name)


def get_chroma_collection(
    chroma_dir: Path = DEFAULT_CHROMA_DIR,
    collection_name: str = COLLECTION_NAME,
) -> chromadb.Collection:
    """Open or create the persistent ChromaDB collection."""
    chroma_dir.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(chroma_dir))
    return client.get_or_create_collection(
        name=collection_name,
        metadata={"hnsw:space": "cosine"},
    )


def run_phase3(
    chunks_path: Path = DEFAULT_CHUNKS_PATH,
    chroma_dir: Path = DEFAULT_CHROMA_DIR,
    collection_name: str = COLLECTION_NAME,
    batch_size: int = 128,
) -> int:
    """Embed all chunks and upsert them into persistent ChromaDB at Data/chroma/."""
    chunks: list[dict[str, Any]] = json.loads(chunks_path.read_text(encoding="utf-8"))
    embedder = get_embedder()

    chroma_dir.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(chroma_dir))
    # Recreate cleanly so re-runs stay idempotent
    existing = [c.name for c in client.list_collections()]
    if collection_name in existing:
        client.delete_collection(name=collection_name)

    collection = client.create_collection(
        name=collection_name,
        metadata={"hnsw:space": "cosine"},
    )

    documents = [c["document"] for c in chunks]
    embeddings = [vec.tolist() for vec in embedder.embed(documents, batch_size=batch_size)]

    for start in range(0, len(chunks), batch_size):
        batch = chunks[start : start + batch_size]
        collection.add(
            ids=[c["id"] for c in batch],
            embeddings=embeddings[start : start + batch_size],
            documents=[c["document"] for c in batch],
            metadatas=[c["metadata"] for c in batch],
        )

    return collection.count()


def search_titles(
    query: str,
    n_results: int = 5,
    where: dict[str, Any] | None = None,
    chroma_dir: Path = DEFAULT_CHROMA_DIR,
) -> list[dict[str, Any]]:
    """Run a semantic similarity search against Data/chroma/."""
    embedder = get_embedder()
    query_vec = next(embedder.embed([query])).tolist()
    collection = get_chroma_collection(chroma_dir=chroma_dir)

    res = collection.query(
        query_embeddings=[query_vec],
        n_results=n_results,
        where=where,
        include=["metadatas", "distances", "documents"],
    )

    hits: list[dict[str, Any]] = []
    ids = res["ids"][0]
    metas = res["metadatas"][0]
    dists = res["distances"][0]
    for tid, meta, dist in zip(ids, metas, dists):
        hits.append(
            {
                "title_id": tid,
                "similarity": round(1.0 - float(dist), 4),
                **meta,
            }
        )
    return hits


if __name__ == "__main__":
    total = run_phase3()
    print(f"ChromaDB persisted at {DEFAULT_CHROMA_DIR} | collection='{COLLECTION_NAME}' | count={total}")
    sample_query = "light-hearted comedy movie about friendship"
    print(f"\nSample comedy search: '{sample_query}'")
    for idx, hit in enumerate(search_titles(sample_query, n_results=5, where={"type": "Movie"}), 1):
        print(
            f"{idx}. {hit['title']} ({hit['release_year']}) | {hit['language']} | "
            f"sim={hit['similarity']} | rating={hit['rating']} | "
            f"cert={hit['certification_in']} | free={hit['free_to_watch']} | "
            f"platforms={hit['platform_groups']}"
        )
