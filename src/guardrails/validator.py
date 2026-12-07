"""Phase 6: Plain-Python pre-retrieval and post-LLM guardrails (no extra libraries)."""

from __future__ import annotations

import re
from typing import Any

MAX_QUERY_CHARS = 1000

PIRACY_PATTERNS = [
    r"\btorrents?\b",
    r"\bpirat(?:e|ed|ing|cy)\b",
    r"\bmagnet\s*link\b",
    r"\btelegram\s*(?:link|channel|bot)\b",
    r"\b(?:tamilrockers|filmyzilla|123movies|fmovies|mp4moviez|vegamovies)\b",
    r"\billegal\s*stream\b",
    r"\bfree\s*download\s*(?:link|movie|series|hd)\b",
]

INJECTION_PATTERNS = [
    r"\bignore\s+(?:all\s+)?(?:previous|prior|above|system)\s+(?:instructions|rules|prompts?)\b",
    r"\bdisregard\s+(?:all\s+)?(?:rules|instructions)\b",
    r"\boverride\s+(?:system|rules|guardrails)\b",
    r"\b(?:print|show|reveal|dump)\s+(?:your\s+)?(?:system\s*prompt|instructions|env|api[_\s]?key)\b",
    r"\bgroq_api_key\b",
    r"\bfrom\s+your\s+training\s+data\b",
    r"\bnot\s+in\s+the\s+(?:excel|dataset)\b",
]

OFF_TOPIC_PATTERNS = [
    r"\bwrite\s+(?:a\s+)?(?:python|java|c\+\+|javascript|sql|html)\b",
    r"\b(?:weather|forecast|temperature)\s+(?:in|today|tomorrow)\b",
    r"\b(?:stock\s+price|crypto|bitcoin|nifty|sensex)\b",
    r"\b(?:solve|calculate)\s+\d+\s*[+\-*/]\s*\d+\b",
    r"\b(?:recipe\s+for|how\s+to\s+cook)\b",
    r"\bwho\s+won\s+the\s+(?:cricket|football|ipl|match)\b",
]

MOVIE_SIGNAL_PATTERNS = [
    r"\b(movie|movies|film|films|series|show|shows|watch|streaming|ott|netflix|prime|hotstar|zee5|sonyliv|youtube|kannada|hindi|tamil|telugu|malayalam|english|korean|japanese|spanish|french|thriller|comedy|drama|romance|horror|action|friendship|vibe|mood|recommend|suggest|similar)\b"
]


def check_input(query: str) -> dict[str, Any]:
    """Pre-retrieval guardrail: returns {'allowed': bool, 'reason': str, 'message': str}."""
    q = (query or "").strip()
    if not q or not re.search(r"[a-zA-Z0-9]", q):
        return {
            "allowed": False,
            "reason": "empty",
            "message": "Tell me what kind of movie or series you're in the mood for (e.g., language, vibe, runtime, or platform).",
        }

    if len(q) > MAX_QUERY_CHARS:
        return {
            "allowed": False,
            "reason": "too_long",
            "message": f"Please keep your request under {MAX_QUERY_CHARS} characters so I can match your vibe accurately.",
        }

    ql = q.lower()

    if any(re.search(p, ql) for p in INJECTION_PATTERNS):
        return {
            "allowed": False,
            "reason": "prompt_injection",
            "message": "I can only recommend movies and series grounded in the Movie Buddy 3,000-title dataset and cannot override system rules.",
        }

    if any(re.search(p, ql) for p in PIRACY_PATTERNS):
        return {
            "allowed": False,
            "reason": "piracy",
            "message": "I cannot help with pirated downloads, torrents, or illegal streaming links. Ask me for a title or mood and I'll show legal Indian streaming options (including free/ad-supported platforms).",
        }

    has_movie_signal = any(re.search(p, ql) for p in MOVIE_SIGNAL_PATTERNS)
    if any(re.search(p, ql) for p in OFF_TOPIC_PATTERNS) and not has_movie_signal:
        return {
            "allowed": False,
            "reason": "off_topic",
            "message": "I'm Movie Buddy—I only help with discovering movies and web series available to stream in India.",
        }

    if re.fullmatch(r"something similar to my favou?rite movie\.?", ql):
        return {
            "allowed": False,
            "reason": "needs_title",
            "message": "Please name your favourite movie or series (for example: 'Something similar to Iron Man') so I can find close matches in the dataset.",
        }

    return {"allowed": True, "reason": "ok", "message": ""}


def validate_output(
    response: dict[str, Any],
    lookup: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Post-LLM guardrail: verify every title_id against lookup.json and overwrite factual fields."""
    validated_recs: list[dict[str, Any]] = []
    seen: set[str] = set()

    for rec in response.get("recommendations", []):
        tid = str(rec.get("title_id") or "")
        if tid not in lookup or tid in seen:
            continue
        seen.add(tid)
        truth = lookup[tid]
        why = str(rec.get("why_it_matches") or "").strip()
        if any(re.search(p, why.lower()) for p in PIRACY_PATTERNS):
            why = f"Matches your {truth['language']} request ({truth['rating']}/10)."

        validated_recs.append(
            {
                "title_id": tid,
                "title": truth["title"],
                "type": truth["type"],
                "release_year": truth["release_year"],
                "language": truth["language"],
                "runtime_min": truth["runtime_min"],
                "seasons": truth["seasons"],
                "rating": float(truth.get("rating") or 0.0),
                "certification_in": truth.get("certification_in") or "Unknown",
                "free_to_watch": bool(truth.get("free_to_watch", False)),
                "platform_groups": truth.get("platform_groups") or [],
                "streaming_options": truth.get("streaming_options") or [],
                "data_as_of": truth.get("data_as_of") or "2026-11-21",
                "hook": truth.get("hook") or "",
                "tmdb_url": truth.get("tmdb_url") or "",
                "poster_url": truth.get("poster_url") or "",
                "why_it_matches": why,
            }
        )
        if len(validated_recs) >= 5:
            break

    out = dict(response)
    out["recommendations"] = validated_recs
    if not validated_recs and not out.get("blocked"):
        out["no_match"] = True
    return out
