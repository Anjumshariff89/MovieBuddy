"""Phase 4: Two-stage hybrid retrieval (ChromaDB where + lookup.json post-filter, no LLM)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from src.ingestion.embedder import DEFAULT_CHROMA_DIR, get_chroma_collection, get_embedder

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
DEFAULT_LOOKUP_PATH = ROOT_DIR / "Data" / "processed" / "lookup.json"

LANGUAGES = [
    "Kannada", "Hindi", "Tamil", "Telugu", "Malayalam",
    "English", "Korean", "Japanese", "Spanish", "French",
]

PLATFORM_ALIASES = {
    "netflix": "Netflix",
    "amazon prime video": "Amazon Prime Video",
    "prime video": "Amazon Prime Video",
    "jiohotstar": "JioHotstar",
    "hotstar": "JioHotstar",
    "zee5": "ZEE5",
    "sonyliv": "SonyLIV",
    "sony liv": "SonyLIV",
    "youtube": "YouTube",
    "apple tv": "Apple TV",
    "mx player": "MX Player",
    "sun nxt": "Sun NXT",
    "vi movies": "Vi Movies and TV",
    "mubi": "MUBI",
    "lionsgate": "Lionsgate Play",
}

AVOID_NOTE_PATTERNS = {
    "Violence": [r"\bno violence\b", r"\bwithout violence\b", r"\bavoid violence\b"],
    "Gore": [r"\bno gore\b", r"\bwithout gore\b", r"\bavoid gore\b"],
    "Drugs": [r"\bno drugs\b", r"\bwithout drugs\b", r"\bavoid drugs\b"],
    "Suicide or self harm": [r"\bno suicide\b", r"\bno self[- ]harm\b", r"\bavoid suicide\b"],
    "Sexual content": [r"\bno sexual\b", r"\bno nudity\b", r"\bavoid sexual\b"],
    "Strong language": [r"\bno strong language\b", r"\bno profanity\b", r"\bno swearing\b"],
}

_EMBEDDER = None
_COLLECTION = None
_LOOKUP: dict[str, dict[str, Any]] | None = None


def _get_resources(
    chroma_dir: Path = DEFAULT_CHROMA_DIR,
    lookup_path: Path = DEFAULT_LOOKUP_PATH,
):
    global _EMBEDDER, _COLLECTION, _LOOKUP
    if _EMBEDDER is None:
        _EMBEDDER = get_embedder()
    if _COLLECTION is None:
        _COLLECTION = get_chroma_collection(chroma_dir=chroma_dir)
    if _LOOKUP is None:
        _LOOKUP = json.loads(lookup_path.read_text(encoding="utf-8"))
    return _EMBEDDER, _COLLECTION, _LOOKUP


def parse_query_filters(query: str, lookup: dict[str, dict[str, Any]] | None = None) -> dict[str, Any]:
    """Deterministically extract facts, free, runtime, platform, and vibe from a query."""
    q = query.strip()
    ql = q.lower()
    filters: dict[str, Any] = {}

    # Content type
    if re.search(r"\b(series|web series|tv show|show|seasons?)\b", ql):
        filters["type"] = "Series"
    elif re.search(r"\b(movie|movies|film|films)\b", ql):
        filters["type"] = "Movie"

    # Languages (supports OR like 'Kannada or Hindi')
    langs = [lang for lang in LANGUAGES if re.search(rf"\b{lang.lower()}\b", ql)]
    if langs:
        filters["languages"] = langs

    # Era (e.g. 90s, 1990s, 2010s) or exact year
    era_match = re.search(r"\b(19\d0|20\d0)s\b", ql)
    short_era = re.search(r"\b(80|90)s\b", ql)
    if era_match:
        filters["era"] = f"{era_match.group(1)}s"
    elif short_era:
        filters["era"] = f"19{short_era.group(1)}s"

    after_yr = re.search(r"\b(?:after|since|from)\s+(19\d{2}|20\d{2})\b", ql)
    exact_yr = re.search(r"\b(?:in|year)\s+(19\d{2}|20\d{2})\b", ql)
    if after_yr:
        filters["min_year"] = int(after_yr.group(1))
    elif exact_yr:
        filters["release_year"] = int(exact_yr.group(1))

    # Free to watch
    if re.search(r"\b(free|free to watch|free with ads|for free)\b", ql):
        filters["free_to_watch"] = True

    # Runtime (hours / minutes)
    hr_match = re.search(r"\b(?:under|less than|below|max|within)\s+(\d+(?:\.\d+)?)\s*(?:hr|hrs|hour|hours|h)\b", ql)
    min_match = re.search(r"\b(?:under|less than|below|max|within)\s+(\d+)\s*(?:min|mins|minute|minutes|m)\b", ql)
    if hr_match:
        filters["max_runtime_min"] = float(hr_match.group(1)) * 60.0
    elif min_match:
        filters["max_runtime_min"] = float(min_match.group(1))
    elif re.search(r"\bshort\s+(?:movie|film)\b", ql):
        filters["max_runtime_min"] = 95.0

    # Seasons
    season_match = re.search(r"\b(?:under|max|up to)\s+(\d+)\s*seasons?\b", ql)
    if season_match:
        filters["max_seasons"] = int(season_match.group(1))

    # Certificate (strictly U; never treat Unknown as U)
    if re.search(r"\b(u-rated|u rated|family-safe|family safe|kids safe)\b", ql):
        filters["certification_in"] = "U"

    # Intensity
    if re.search(r"\b(light-hearted|light hearted|lighthearted|light)\b", ql):
        filters["intensity"] = "Light"
    elif re.search(r"\b(heavy|intense|dark|gritty)\b", ql):
        filters["intensity"] = "Heavy"

    # Watch with
    for ww in ["Family", "Friends", "Alone", "Date"]:
        if re.search(rf"\b{ww.lower()}\b", ql):
            filters["watch_with"] = ww
            break

    # Platform group
    for alias, canonical in PLATFORM_ALIASES.items():
        if re.search(rf"\b{re.escape(alias)}\b", ql):
            filters["platform_group"] = canonical
            break

    # Content notes to avoid
    avoid = [
        note
        for note, pats in AVOID_NOTE_PATTERNS.items()
        if any(re.search(p, ql) for p in pats)
    ]
    if avoid:
        filters["avoid_notes"] = avoid

    # Similarity query: 'like [Title]' or 'similar to [Title]'
    sim_match = re.search(r"(?:similar to|something like|like)\s+['\"]?([^?.!]+)['\"]?", ql)
    if sim_match and lookup:
        candidate_name = sim_match.group(1).strip()
        for tid, rec in lookup.items():
            if str(rec.get("title", "")).lower() == candidate_name:
                filters["similar_to_id"] = tid
                filters["similar_to_title"] = rec["title"]
                break

    return filters


def build_chroma_where(filters: dict[str, Any]) -> dict[str, Any] | None:
    """Build ChromaDB scalar metadata where clause from extracted filters."""
    clauses: list[dict[str, Any]] = []

    if "type" in filters:
        clauses.append({"type": {"$eq": filters["type"]}})
    if "languages" in filters:
        langs = filters["languages"]
        clauses.append({"language": {"$eq": langs[0]}} if len(langs) == 1 else {"language": {"$in": langs}})
    if "era" in filters:
        clauses.append({"era": {"$eq": filters["era"]}})
    if "release_year" in filters:
        clauses.append({"release_year": {"$eq": filters["release_year"]}})
    if "min_year" in filters:
        clauses.append({"release_year": {"$gte": filters["min_year"]}})
    if filters.get("free_to_watch"):
        clauses.append({"free_to_watch": {"$eq": True}})
    if "max_runtime_min" in filters:
        clauses.append({"runtime_min": {"$gt": 0.0}})
        clauses.append({"runtime_min": {"$lte": filters["max_runtime_min"]}})
    if "max_seasons" in filters:
        clauses.append({"seasons": {"$gt": 0}})
        clauses.append({"seasons": {"$lte": filters["max_seasons"]}})
    if "certification_in" in filters:
        clauses.append({"certification_in": {"$eq": filters["certification_in"]}})
    if "intensity" in filters:
        clauses.append({"intensity": {"$eq": filters["intensity"]}})

    if not clauses:
        return None
    if len(clauses) == 1:
        return clauses[0]
    return {"$and": clauses}


def _passes_post_filters(rec: dict[str, Any], filters: dict[str, Any]) -> bool:
    """Apply lookup.json post-filters for platform_group, free access_type, watch_with, avoid_notes."""
    if filters.get("similar_to_id") == rec.get("title_id"):
        return False

    platform = filters.get("platform_group")
    if platform:
        options = rec.get("streaming_options") or []
        matching_opts = [o for o in options if o.get("platform_group") == platform]
        if not matching_opts:
            return False
        if filters.get("free_to_watch"):
            if not any(o.get("access_type") in {"Free", "Free with ads"} for o in matching_opts):
                return False

    if "watch_with" in filters:
        ww = str(rec.get("watch_with") or "")
        if filters["watch_with"] not in ww and "Anyone" not in ww:
            return False

    if "avoid_notes" in filters:
        notes = str(rec.get("content_notes") or "")
        if any(bad in notes for bad in filters["avoid_notes"]):
            return False

    return True


def _diagnose_no_match(
    query_vec: list[float],
    filters: dict[str, Any],
    collection,
    lookup: dict[str, dict[str, Any]],
) -> list[str]:
    """Identify which filter(s) caused 0 matches and suggest relaxations."""
    suggestions: list[str] = []
    relax_keys = ["platform_group", "free_to_watch", "max_runtime_min", "certification_in", "intensity", "era", "languages", "type"]
    for key in relax_keys:
        if key not in filters:
            continue
        relaxed = {k: v for k, v in filters.items() if k != key}
        where = build_chroma_where(relaxed)
        res = collection.query(query_embeddings=[query_vec], n_results=30, where=where, include=["metadatas"])
        ids = res["ids"][0]
        survivors = [tid for tid in ids if tid in lookup and _passes_post_filters(lookup[tid], relaxed)]
        if survivors:
            suggestions.append(f"Relaxing '{key}' ({filters[key]}) yields {len(survivors)}+ matching titles.")
    if not suggestions:
        suggestions.append("Try broadening multiple filters (e.g., language, runtime, or free-to-watch).")
    return suggestions


def retrieve(
    query: str,
    n_results: int = 5,
    chroma_dir: Path = DEFAULT_CHROMA_DIR,
    lookup_path: Path = DEFAULT_LOOKUP_PATH,
) -> dict[str, Any]:
    """Run two-stage hybrid retrieval and return up to n_results grounded candidates or no-match info."""
    embedder, collection, lookup = _get_resources(chroma_dir=chroma_dir, lookup_path=lookup_path)
    filters = parse_query_filters(query, lookup=lookup)

    semantic_text = (
        lookup[filters["similar_to_id"]]["search_text"]
        if "similar_to_id" in filters and filters["similar_to_id"] in lookup
        else query
    )
    query_vec = next(embedder.embed([semantic_text])).tolist()
    where = build_chroma_where(filters)

    res = collection.query(
        query_embeddings=[query_vec],
        n_results=40,
        where=where,
        include=["metadatas", "distances"],
    )

    candidates: list[dict[str, Any]] = []
    for tid, dist in zip(res["ids"][0], res["distances"][0]):
        rec = lookup.get(tid)
        if not rec or not _passes_post_filters(rec, filters):
            continue
        sim = 1.0 - float(dist)
        rating = float(rec.get("rating") or 0.0)
        score = round(sim + 0.015 * (rating / 10.0), 4)
        candidates.append(
            {
                "title_id": tid,
                "title": rec["title"],
                "type": rec["type"],
                "release_year": rec["release_year"],
                "language": rec["language"],
                "runtime_min": rec["runtime_min"],
                "seasons": rec["seasons"],
                "rating": rating,
                "certification_in": rec["certification_in"],
                "free_to_watch": rec["free_to_watch"],
                "platform_groups": rec["platform_groups"],
                "streaming_options": rec["streaming_options"],
                "hook": rec["hook"],
                "tmdb_url": rec["tmdb_url"],
                "similarity": round(sim, 4),
                "score": score,
            }
        )

    candidates.sort(key=lambda x: x["score"], reverse=True)
    top_results = candidates[:n_results]

    if not top_results:
        return {
            "query": query,
            "filters": filters,
            "results": [],
            "no_match": True,
            "message": "No matching titles were found in the 3,000-title dataset.",
            "suggestions": _diagnose_no_match(query_vec, filters, collection, lookup),
        }

    return {
        "query": query,
        "filters": filters,
        "results": top_results,
        "no_match": False,
        "message": f"Found {len(top_results)} matching title(s).",
        "suggestions": [],
    }


if __name__ == "__main__":
    demo_queries = [
        "Something light about friendship, Kannada or Hindi, under 2 hours, free to watch.",
        "Recommend a thriller series available for free.",
        "Free French horror series on Netflix under 30 minutes from 1980s.",
    ]
    for idx, q in enumerate(demo_queries, 1):
        print(f"\n=== Question {idx}: {q} ===")
        out = retrieve(q, n_results=5)
        print(f"Extracted filters: {out['filters']}")
        if out["no_match"]:
            print(f"NO MATCH: {out['message']}")
            for s in out["suggestions"]:
                print(f"  - Suggestion: {s}")
        else:
            for rank, item in enumerate(out["results"], 1):
                print(
                    f"  {rank}. {item['title']} ({item['release_year']}) | {item['type']} | "
                    f"{item['language']} | score={item['score']} (sim={item['similarity']}) | "
                    f"runtime={item['runtime_min']}m | free={item['free_to_watch']} | "
                    f"platforms={item['platform_groups']}"
                )
