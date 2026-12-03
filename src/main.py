"""Creates the FastAPI app. Each feature's endpoints live in their own file in src/routers/.

Start the API from the project folder:   uvicorn src.main:app --reload
Then open http://127.0.0.1:8000/docs to try the endpoints.
"""
import logging
import time
import uuid

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from src.config import setup_logging
from src.database import DatabaseNotReady
from src.routers import genre_profile, genres, mood_map, popularity, system

setup_logging()
logger = logging.getLogger(__name__)

app = FastAPI(title="Vibe Check API")


@app.middleware("http")
async def log_every_request(request: Request, call_next):
    """Give every request a short ID, time it, log it, and turn any crash into a clean 500."""
    request_id = uuid.uuid4().hex[:8]
    request.state.request_id = request_id
    start = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        logger.exception(f"[{request_id}] Unhandled error on {request.method} {request.url.path}")
        response = JSONResponse(
            status_code=500,
            content={"detail": "Internal server error", "request_id": request_id},
        )
    elapsed_ms = (time.perf_counter() - start) * 1000
    response.headers["X-Request-ID"] = request_id
    logger.info(f"[{request_id}] {request.method} {request.url.path} -> {response.status_code} ({elapsed_ms:.0f} ms)")
    return response


@app.exception_handler(DatabaseNotReady)
async def database_not_ready(request: Request, exc: DatabaseNotReady):
    """The database hasn't been loaded yet, so answer 503 (service unavailable) with a clear message."""
    return JSONResponse(
        status_code=503,
        content={"detail": str(exc), "request_id": getattr(request.state, "request_id", None)},
    )


# Every feature's router is already plugged in here, so feature branches never need to edit
# this file. Each person only works in their own router, page, and test file.
app.include_router(system.router)
app.include_router(genres.router)
app.include_router(mood_map.router)
app.include_router(genre_profile.router)
app.include_router(popularity.router)
