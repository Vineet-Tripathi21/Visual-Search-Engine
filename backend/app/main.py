"""
FastAPI application entry point.

* Configures CORS middleware.
* Uses a lifespan context manager to load CLIP, FAISS, and initialise the DB
  once at startup.
* Mounts static file serving for the ``uploads/`` directory.
* Includes all API routers.
"""

import logging
import os
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.database import SessionLocal, init_db
from app.services.clip_service import CLIPService
from app.services.faiss_service import FAISSService
from app.services.search_service import _get_keyword_index

logger = logging.getLogger(__name__)

# --------------------------------------------------------------------------
# Logging setup
# --------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
)


# --------------------------------------------------------------------------
# Lifespan (startup / shutdown)
# --------------------------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator:
    """
    Application lifespan context.

    On startup:
    1. Create database tables.
    2. Load the CLIP model.
    3. Load the FAISS index (if a saved index file exists).
    4. Ensure the uploads directory exists.
    """
    logger.info("Starting up Visual Product Search API …")

    # 1. Database
    init_db()
    logger.info("Database tables created / verified.")

    # 2. CLIP
    clip_service = CLIPService()
    try:
        clip_service.load_model()
    except Exception as exc:
        logger.error("Failed to load CLIP model: %s", exc)
        # We still start – the search endpoints will return 503
        clip_service._model = None  # ensure is_ready == False

    # 3. FAISS
    faiss_service = FAISSService()
    if os.path.isfile(settings.FAISS_INDEX_PATH):
        faiss_service.load_index(settings.FAISS_INDEX_PATH)
    else:
        logger.info("No FAISS index found at '%s' – starting with empty index.", settings.FAISS_INDEX_PATH)

    # 4. Uploads directory
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

    # 5. Keyword index for text search (built now so the first search isn't slow)
    db = SessionLocal()
    try:
        _get_keyword_index(db)
    finally:
        db.close()

    # Store on app.state so routers can access them via request.app.state
    app.state.clip_service = clip_service
    app.state.faiss_service = faiss_service

    yield  # ---- application is running ----

    logger.info("Shutting down Visual Product Search API …")


# --------------------------------------------------------------------------
# Application factory
# --------------------------------------------------------------------------

app = FastAPI(
    title="Visual Product Search API",
    description="AI-powered visual product search engine using CLIP and FAISS.",
    version="1.0.0",
    lifespan=lifespan,
)

# --------------------------------------------------------------------------
# CORS
# --------------------------------------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --------------------------------------------------------------------------
# Static files – serve uploaded images
# --------------------------------------------------------------------------

os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")

# --------------------------------------------------------------------------
# Routers
# --------------------------------------------------------------------------

from app.routers import search, products, admin  # noqa: E402

app.include_router(search.router)
app.include_router(products.router)
app.include_router(admin.router)


# --------------------------------------------------------------------------
# Root health-check
# --------------------------------------------------------------------------

@app.get("/", tags=["Health"])
def root():
    """Root health-check endpoint."""
    return {"status": "ok", "message": "Visual Product Search API"}


@app.get("/health", tags=["Health"])
def health(request_obj=None):
    """Detailed health check including service readiness."""
    clip_ready = getattr(app.state, "clip_service", None) is not None and app.state.clip_service.is_ready
    faiss_ready = getattr(app.state, "faiss_service", None) is not None and app.state.faiss_service.is_ready
    faiss_vectors = app.state.faiss_service.total_vectors if faiss_ready else 0
    return {
        "status": "ok",
        "clip_model_loaded": clip_ready,
        "faiss_index_loaded": faiss_ready,
        "faiss_total_vectors": faiss_vectors,
    }
