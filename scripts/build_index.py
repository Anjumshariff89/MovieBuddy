"""Offline ingestion pipeline runner: Phases 1 -> 2 -> 3."""

from src.ingestion.chunker import run_phase2
from src.ingestion.embedder import run_phase3
from src.ingestion.loader import run_phase1


def main() -> None:
    p1 = run_phase1()
    print(f"[Phase 1] Cleaned {p1['titles_count']} titles and {p1['where_to_watch_count']} streaming rows.")
    p2 = run_phase2()
    print(f"[Phase 2] Built {len(p2)} chunks.")
    count = run_phase3()
    print(f"[Phase 3] Embedded and persisted {count} vectors in Data/chroma/.")


if __name__ == "__main__":
    main()
