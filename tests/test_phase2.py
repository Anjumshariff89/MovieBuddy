import json

from src.ingestion.chunker import DEFAULT_CHUNKS_PATH, run_phase2


def test_phase2_chunks_created_and_valid():
    chunks = run_phase2()
    assert len(chunks) == 3000
    assert DEFAULT_CHUNKS_PATH.exists()

    loaded = json.loads(DEFAULT_CHUNKS_PATH.read_text(encoding="utf-8"))
    assert len(loaded) == 3000

    seen_ids = set()
    for chunk in loaded:
        cid = chunk["id"]
        assert cid not in seen_ids
        seen_ids.add(cid)
        assert isinstance(chunk["document"], str) and len(chunk["document"]) > 0
        meta = chunk["metadata"]
        assert meta["title_id"] == cid
        for k, v in meta.items():
            assert isinstance(v, (str, int, float, bool)), f"{cid}.{k} has invalid type {type(v)}"
