"""PlacementFlow — FastAPI Application Entry Point.

Launches the FastAPI server with all routes, CORS, WebSocket support,
and database initialization.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from placementflow.config import get_settings
from placementflow.database import init_db
from placementflow.api import goals, applications, agents, resume, dashboard
from placementflow.orchestrator.state_manager import get_state_manager

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("placementflow")


# ---------------------------------------------------------------------------
# App lifespan
# ---------------------------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    logger.info("🚀 PlacementFlow starting up...")
    settings = get_settings()

    # Initialize database
    await init_db()
    logger.info("✅ Database initialized at %s", settings.DB_PATH)

    # Log config
    logger.info("📋 LLM Provider: %s", settings.LLM_PROVIDER)
    logger.info("📋 Fallback Chain: %s", " → ".join(settings.LLM_FALLBACK_CHAIN))
    logger.info("📋 Groq Model: %s (key: %s)", settings.GROQ_MODEL, "✅" if settings.GROQ_API_KEY else "❌")
    logger.info("📋 Gemini Model: %s (key: %s)", settings.GEMINI_MODEL, "✅" if settings.GEMINI_API_KEY else "❌")
    logger.info("📋 Ollama: %s (%s)", settings.OLLAMA_URL, settings.OLLAMA_MODEL)
    logger.info("📋 CORS Origins: %s", settings.CORS_ORIGINS)

    yield

    logger.info("👋 PlacementFlow shutting down...")
    # Cleanup LLM client
    from placementflow.services.llm_client import get_llm_client
    client = get_llm_client()
    await client.close()


# ---------------------------------------------------------------------------
# App creation
# ---------------------------------------------------------------------------

app = FastAPI(
    title="PlacementFlow",
    description="Autonomous placement agent system for students",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS
settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routes
app.include_router(goals.router)
app.include_router(applications.router)
app.include_router(agents.router)
app.include_router(resume.router)
app.include_router(dashboard.router)

# Serve built frontend in production
import os as _os
_frontend_dist = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "static")
if _os.path.isdir(_frontend_dist):
    frontend_app = StaticFiles(directory=_frontend_dist, html=True)
    app.mount("/", frontend_app, name="frontend")
    logger.info("✅ Serving frontend from %s", _frontend_dist)


# ---------------------------------------------------------------------------
# WebSocket for real-time updates
# ---------------------------------------------------------------------------

_ws_clients: list[WebSocket] = []


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time agent status updates."""
    await websocket.accept()
    _ws_clients.append(websocket)
    logger.info("WebSocket client connected (%d total)", len(_ws_clients))

    # Register state listener — pushes agent results, logs, and decisions
    async def broadcast_state(state):
        dead = []
        for ws in _ws_clients:
            try:
                await ws.send_json({
                    "type": "state_update",
                    "data": state.model_dump(),
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                })
            except Exception:
                dead.append(ws)
        for ws in dead:
            if ws in _ws_clients:
                _ws_clients.remove(ws)

    state_manager = get_state_manager()
    state_manager.add_listener(broadcast_state)

    try:
        while True:
            data = await websocket.receive_text()
            # Handle incoming messages (e.g., chat, commands)
            try:
                msg = json.loads(data)
                msg_type = msg.get("type", "")
                if msg_type == "ping":
                    await websocket.send_json({"type": "pong"})
            except json.JSONDecodeError:
                pass
    except WebSocketDisconnect:
        _ws_clients.remove(websocket)
        state_manager.remove_listener(broadcast_state)
        logger.info("WebSocket client disconnected (%d remaining)", len(_ws_clients))


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------

@app.get("/health")
async def health():
    """Detailed health check."""
    settings = get_settings()
    return {
        "status": "healthy",
        "database": str(settings.DB_PATH),
        "llm_provider": settings.LLM_PROVIDER,
        "has_gemini_key": bool(settings.GEMINI_API_KEY),
    }


# ---------------------------------------------------------------------------
# Run with uvicorn
# ---------------------------------------------------------------------------

def main():
    """Run the server."""
    import uvicorn
    settings = get_settings()
    uvicorn.run(
        "placementflow.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
    )


if __name__ == "__main__":
    main()
