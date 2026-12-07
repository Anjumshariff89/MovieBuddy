"""Phase 7: Lightweight Starlette + Uvicorn server for Movie Buddy UI and API."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import FileResponse, JSONResponse
from starlette.routing import Route

from src.retrieval.generator import generate_recommendations
from src.retrieval.retriever import _get_resources

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
UI_HTML_PATH = ROOT_DIR / "ui" / "index.html"


async def home(request: Request) -> FileResponse:
    """Serve the single-page Movie Buddy UI."""
    return FileResponse(UI_HTML_PATH, media_type="text/html")


async def health(request: Request) -> JSONResponse:
    """Health check endpoint for Render."""
    return JSONResponse({"status": "ok"})


async def recommend(request: Request) -> JSONResponse:
    """Run Phase 4-6 RAG + Guardrail pipeline for a user query."""
    try:
        payload = await request.json()
    except Exception:
        return JSONResponse({"error": "Invalid JSON body."}, status_code=400)

    query = str(payload.get("query") or "")
    result = generate_recommendations(query)
    return JSONResponse(result)


@asynccontextmanager
async def lifespan(app: Starlette):
    """Pre-load FastEmbed, ChromaDB, and lookup.json once at server startup."""
    _get_resources()
    yield


app = Starlette(
    routes=[
        Route("/", endpoint=home, methods=["GET"]),
        Route("/health", endpoint=health, methods=["GET"]),
        Route("/api/recommend", endpoint=recommend, methods=["POST"]),
    ],
    lifespan=lifespan,
)
