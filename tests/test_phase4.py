from src.retrieval.retriever import retrieve


def test_phase4_multi_filter_kannada_or_hindi_free_under_2h():
    out = retrieve("Something light about friendship, Kannada or Hindi, under 2 hours, free to watch.")
    assert out["no_match"] is False
    assert 1 <= len(out["results"]) <= 5
    for r in out["results"]:
        assert r["language"] in {"Kannada", "Hindi"}
        assert r["free_to_watch"] is True
        assert 0 < r["runtime_min"] <= 120.0


def test_phase4_thriller_series_free():
    out = retrieve("Recommend a thriller series available for free.")
    assert out["no_match"] is False
    assert 1 <= len(out["results"]) <= 5
    for r in out["results"]:
        assert r["type"] == "Series"
        assert r["free_to_watch"] is True


def test_phase4_no_match_returns_diagnostic():
    out = retrieve("Free French horror series on Netflix under 30 minutes from 1980s.")
    assert out["no_match"] is True
    assert out["results"] == []
    assert "No matching titles" in out["message"]
    assert len(out["suggestions"]) >= 1
