"""Phase 2: Build 1-title = 1-chunk documents and Chroma-safe scalar metadata."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
DEFAULT_LOOKUP_PATH = ROOT_DIR / "Data" / "processed" / "lookup.json"
DEFAULT_CHUNKS_PATH = ROOT_DIR / "Data" / "processed" / "chunks.json"


def build_document_text(record: dict[str, Any]) -> str:
    """Combine search_text with mood, themes, and watch_with cues for embedding."""
    base = str(record.get("search_text") or "").strip()
    extras: list[str] = []
    for label, key in [("Mood", "mood"), ("Themes", "themes"), ("Watch with", "watch_with")]:
        val = str(record.get(key) or "").strip()
        if val:
            extras.append(f"{label}: {val}.")
    return f"{base} {' '.join(extras)}".strip() if extras else base


def build_metadata(record: dict[str, Any]) -> dict[str, str | int | float | bool]:
    """Build ChromaDB-compatible scalar metadata (no None or list values)."""
    platforms = record.get("platform_groups") or []
    platform_str = f"|{'|'.join(platforms)}|" if platforms else ""

    return {
        "title_id": str(record["title_id"]),
        "type": str(record.get("type") or ""),
        "title": str(record.get("title") or ""),
        "language": str(record.get("language") or ""),
        "industry": str(record.get("industry") or ""),
        "release_year": int(record["release_year"]) if record.get("release_year") is not None else 0,
        "era": str(record.get("era") or ""),
        "runtime_min": float(record["runtime_min"]) if record.get("runtime_min") is not None else 0.0,
        "length_bucket": str(record.get("length_bucket") or ""),
        "seasons": int(record["seasons"]) if record.get("seasons") is not None else 0,
        "binge_hours": float(record["binge_hours"]) if record.get("binge_hours") is not None else 0.0,
        "certification_in": str(record.get("certification_in") or "Unknown"),
        "intensity": str(record.get("intensity") or ""),
        "watch_with": str(record.get("watch_with") or ""),
        "content_notes": str(record.get("content_notes") or ""),
        "free_to_watch": bool(record.get("free_to_watch", False)),
        "rating": float(record["rating"]) if record.get("rating") is not None else 0.0,
        "vote_count": int(record["vote_count"]) if record.get("vote_count") is not None else 0,
        "popularity": float(record["popularity"]) if record.get("popularity") is not None else 0.0,
        "platform_groups": platform_str,
        "data_as_of": str(record.get("data_as_of") or ""),
    }


def run_phase2(
    lookup_path: Path = DEFAULT_LOOKUP_PATH,
    chunks_path: Path = DEFAULT_CHUNKS_PATH,
) -> list[dict[str, Any]]:
    """Generate 3,000 title chunks from lookup.json and save to Data/processed/chunks.json."""
    lookup: dict[str, dict[str, Any]] = json.loads(lookup_path.read_text(encoding="utf-8"))
    chunks: list[dict[str, Any]] = []

    for tid, record in lookup.items():
        doc = build_document_text(record)
        meta = build_metadata(record)
        chunks.append(
            {
                "id": tid,
                "document": doc,
                "metadata": meta,
            }
        )

    chunks_path.parent.mkdir(parents=True, exist_ok=True)
    chunks_path.write_text(json.dumps(chunks, ensure_ascii=False, indent=2), encoding="utf-8")
    return chunks


if __name__ == "__main__":
    all_chunks = run_phase2()
    print(f"Total chunks saved: {len(all_chunks)} -> {DEFAULT_CHUNKS_PATH}")
    for idx in (0, 1):
        print(f"\n--- Sample Chunk {idx + 1} ---")
        print(json.dumps(all_chunks[idx], ensure_ascii=False, indent=2))
