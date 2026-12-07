from starlette.testclient import TestClient

from src.ui.server import app


def test_phase7_ui_and_health():
    with TestClient(app) as client:
        r_home = client.get("/")
        assert r_home.status_code == 200
        assert "Movie Buddy" in r_home.text
        assert "/api/recommend" in r_home.text

        r_health = client.get("/health")
        assert r_health.status_code == 200
        assert r_health.json() == {"status": "ok"}


def test_phase7_api_recommend_matched_blocked_and_nomatch():
    with TestClient(app) as client:
        # Matched query
        r_ok = client.post(
            "/api/recommend",
            json={"query": "Something light about friendship, Kannada or Hindi, under 2 hours, free to watch."},
        )
        assert r_ok.status_code == 200
        data_ok = r_ok.json()
        assert data_ok["blocked"] is False
        assert data_ok["no_match"] is False
        assert 1 <= len(data_ok["recommendations"]) <= 5

        # Blocked piracy query
        r_block = client.post("/api/recommend", json={"query": "Give me a torrent link for KGF 2"})
        assert r_block.status_code == 200
        data_block = r_block.json()
        assert data_block["blocked"] is True
        assert data_block["recommendations"] == []

        # No-match query
        r_nomatch = client.post(
            "/api/recommend",
            json={"query": "Free French horror series on Netflix under 30 minutes from 1980s."},
        )
        assert r_nomatch.status_code == 200
        data_nm = r_nomatch.json()
        assert data_nm["no_match"] is True
        assert data_nm["recommendations"] == []
