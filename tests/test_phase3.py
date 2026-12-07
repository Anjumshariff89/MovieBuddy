from src.ingestion.embedder import DEFAULT_CHROMA_DIR, get_chroma_collection, search_titles


def test_phase3_chroma_populated_and_comedy_query():
    assert DEFAULT_CHROMA_DIR.exists()
    collection = get_chroma_collection()
    assert collection.count() == 3000

    results = search_titles(
        "light-hearted comedy movie about friendship",
        n_results=5,
        where={"type": "Movie"},
    )
    assert len(results) == 5
    for r in results:
        assert r["type"] == "Movie"
        assert r["similarity"] > 0.3
        assert "title_id" in r and "title" in r
