"""
Search router – image and multimodal visual search endpoints.
"""

import logging
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, Request, UploadFile
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.schemas import SearchImageResponse, SearchResult
from app.services.clip_service import CLIPService
from app.services.faiss_service import FAISSService
from app.services.search_service import SearchService
from app.utils.helpers import save_upload_file, get_session_id

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/search", tags=["Search"])


def _get_services(request: Request) -> tuple:
    """Retrieve the shared service singletons from app.state."""
    clip_service: CLIPService = request.app.state.clip_service
    faiss_service: FAISSService = request.app.state.faiss_service
    return clip_service, faiss_service


# ------------------------------------------------------------------
# POST /api/search/image
# ------------------------------------------------------------------

@router.post("/image", response_model=SearchImageResponse)
def search_by_image(
    request: Request,
    file: UploadFile = File(..., description="Product image to search for"),
    top_k: int = Form(default=10, ge=1, le=50),
    category: Optional[str] = Form(default=None),
    x_session_id: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
) -> SearchImageResponse:
    """
    Upload an image and find visually similar products in the catalog.

    The image is encoded with CLIP, then matched against the FAISS index.
    Results are re-ranked and returned as a list of products with similarity
    percentages.
    """
    clip_service, faiss_service = _get_services(request)

    if not clip_service.is_ready:
        raise HTTPException(status_code=503, detail="CLIP model is not loaded yet.")
    if not faiss_service.is_ready:
        raise HTTPException(status_code=503, detail="FAISS index is not loaded yet.")

    # Validate file type
    content_type = file.content_type or ""
    if not content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail=f"Uploaded file is not an image (got {content_type}).")

    # Save uploaded file
    try:
        file_bytes = file.file.read()
        image_path = save_upload_file(file_bytes, file.filename or "upload.jpg")
    except Exception as exc:
        logger.error("Failed to save uploaded file: %s", exc)
        raise HTTPException(status_code=500, detail="Failed to save uploaded image.")

    # Build filters
    filters = {}
    if category:
        filters["category"] = category

    # Search
    try:
        search_svc = SearchService(clip_service, faiss_service, db)
        results = search_svc.search_by_image(image_path, top_k=top_k, filters=filters or None)
        search_id = search_svc.save_search_history(
            search_type="image",
            results=results,
            uploaded_image_path=image_path,
            session_id=get_session_id(x_session_id),
        )
    except Exception as exc:
        logger.exception("Search failed: %s", exc)
        raise HTTPException(status_code=500, detail="Search failed. Please try again.")

    return SearchImageResponse(results=results, search_id=search_id)


# ------------------------------------------------------------------
# POST /api/search/multimodal
# ------------------------------------------------------------------

@router.post("/multimodal", response_model=SearchImageResponse)
def search_multimodal(
    request: Request,
    file: UploadFile = File(..., description="Product image"),
    text: str = Form(..., description="Text query to refine the search"),
    image_weight: float = Form(default=0.7, ge=0.0, le=1.0),
    top_k: int = Form(default=10, ge=1, le=50),
    category: Optional[str] = Form(default=None),
    x_session_id: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
) -> SearchImageResponse:
    """
    Multimodal search: upload an image **and** provide a text query.

    The CLIP embeddings for both modalities are blended using
    ``image_weight`` (default 0.7 for image, 0.3 for text) and
    then matched against the FAISS index.
    """
    clip_service, faiss_service = _get_services(request)

    if not clip_service.is_ready:
        raise HTTPException(status_code=503, detail="CLIP model is not loaded yet.")
    if not faiss_service.is_ready:
        raise HTTPException(status_code=503, detail="FAISS index is not loaded yet.")

    content_type = file.content_type or ""
    if not content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail=f"Uploaded file is not an image (got {content_type}).")

    try:
        file_bytes = file.file.read()
        image_path = save_upload_file(file_bytes, file.filename or "upload.jpg")
    except Exception as exc:
        logger.error("Failed to save uploaded file: %s", exc)
        raise HTTPException(status_code=500, detail="Failed to save uploaded image.")

    filters = {}
    if category:
        filters["category"] = category

    try:
        search_svc = SearchService(clip_service, faiss_service, db)
        results = search_svc.search_multimodal(
            image_path, text, image_weight=image_weight, top_k=top_k, filters=filters or None,
        )
        search_id = search_svc.save_search_history(
            search_type="multimodal",
            results=results,
            query_text=text,
            uploaded_image_path=image_path,
            session_id=get_session_id(x_session_id),
        )
    except Exception as exc:
        logger.exception("Multimodal search failed: %s", exc)
        raise HTTPException(status_code=500, detail="Search failed. Please try again.")

    return SearchImageResponse(results=results, search_id=search_id)


# ------------------------------------------------------------------
# POST /api/search/text
# ------------------------------------------------------------------

@router.post("/text", response_model=SearchImageResponse)
def search_by_text(
    request: Request,
    text: str = Form(..., description="Text description of the product"),
    top_k: int = Form(default=10, ge=1, le=50),
    category: Optional[str] = Form(default=None),
    x_session_id: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
) -> SearchImageResponse:
    """
    Text-only search: find products by describing what you're looking for.

    The text query is encoded with CLIP and matched against the FAISS index.
    """
    clip_service, faiss_service = _get_services(request)

    if not clip_service.is_ready:
        raise HTTPException(status_code=503, detail="CLIP model is not loaded yet.")
    if not faiss_service.is_ready:
        raise HTTPException(status_code=503, detail="FAISS index is not loaded yet.")

    filters = {}
    if category:
        filters["category"] = category

    try:
        search_svc = SearchService(clip_service, faiss_service, db)
        results = search_svc.search_by_text(text, top_k=top_k, filters=filters or None)
        search_id = search_svc.save_search_history(
            search_type="text",
            results=results,
            query_text=text,
            session_id=get_session_id(x_session_id),
        )
    except Exception as exc:
        logger.exception("Text search failed: %s", exc)
        raise HTTPException(status_code=500, detail="Search failed. Please try again.")

    return SearchImageResponse(results=results, search_id=search_id)
