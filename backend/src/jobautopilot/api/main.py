"""jobautoapply REST API — FastAPI application entry point."""

from __future__ import annotations

import os
import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from jobautopilot.api.routes import jobs, pipeline, profile
from jobautopilot.api.schemas import HealthResponse


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize DB and LLM client on startup."""
    from jobautopilot.config import ensure_dirs, load_env
    from jobautopilot.database import init_db

    load_env()
    ensure_dirs()
    init_db()

    # Store a threading lock for LLM client access
    app.state.llm_lock = threading.Lock()

    yield


app = FastAPI(
    title="jobautoapply",
    description="Autonomous job application agent API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:3000",
        "https://*.vercel.app",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(jobs.router, prefix="/api/v1", tags=["jobs"])
app.include_router(profile.router, prefix="/api/v1", tags=["profile"])
app.include_router(pipeline.router, prefix="/api/v1", tags=["pipeline"])


@app.get("/health", response_model=HealthResponse)
async def health():
    return HealthResponse()


if __name__ == "__main__":
    import uvicorn

    port = int(os.environ.get("PORT", 8000))
    uvicorn.run("jobautopilot.api.main:app", host="0.0.0.0", port=port, reload=False)
