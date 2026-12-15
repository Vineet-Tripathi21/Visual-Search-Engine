"""
Admin router – product management, embedding generation, and analytics.
"""

import json
import logging
import secrets
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, Request, UploadFile
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import Product, SearchHistory
from app.schemas import (
    AnalyticsResponse,
    MessageResponse,
    ProductResponse,
    RecentSearch,
)
from app.services.clip_service import CLIPService
from app.services.faiss_service import FAISSService
from app.services.search_service import invalidate_keyword_index
from app.utils.helpers import save_upload_file

import numpy as np

logger = logging.getLogger(__name__)

def require_admin_key(x_admin_key: Optional[str] = Header(default=None)) -> None:
    """Reject requests without the configured admin key."""
    if not settings.ADMIN_API_KEY:
        raise HTTPException(status_code=503, detail="Admin API is disabled: set ADMIN_API_KEY in .env.")
    if not x_admin_key or not secrets.compare_digest(x_admin_key, settings.ADMIN_API_KEY):
        raise HTTPException(status_code=401, detail="Missing or invalid X-Admin-Key header.")


router = APIRouter(prefix="/api/admin", tags=["Admin"], dependencies=[Depends(require_admin_key)])


# ------------------------------------------------------------------
# POST /api/admin/products
# ------------------------------------------------------------------

@router.post("/products", response_model=ProductResponse, status_code=201)
def create_product(
    request: Request,
    name: str = Form(...),
    brand: Optional[str] = Form(default=None),
    category: Optional[str] = Form(default=None),
    price: Optional[float] = Form(default=None),
    description: Optional[str] = Form(default=None),
    image_url: Optional[str] = Form(default=None),
    image: Optional[UploadFile] = File(default=None),
    db: Session = Depends(get_db),
) -> ProductResponse:
    """
    Create a new product.

    Accepts form data. If an image file is uploaded it is saved to the
    uploads directory and its path is stored as ``image_url``.  If
    ``image_url`` is supplied as text instead, it is stored directly.

    When the CLIP + FAISS services are ready the new product's embedding
    is computed and added to the live index immediately.
    """
    # Handle image upload vs. URL
    final_image_url = image_url
    if image is not None:
        try:
            final_image_url = save_upload_file(image.file.read())
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    product = Product(
        name=name,
        brand=brand,
        category=category,
        price=price,
        description=description,
        image_url=final_image_url,
    )
    db.add(product)
    db.commit()
    db.refresh(product)
    invalidate_keyword_index()

    # Live-index the new product if services are ready
    clip_service: CLIPService = request.app.state.clip_service
    faiss_service: FAISSService = request.app.state.faiss_service

    if clip_service.is_ready and final_image_url:
        try:
            embedding = clip_service.encode_image(final_image_url)
            faiss_service.add_vector(embedding, product.id)
            logger.info("Live-indexed new product id=%d", product.id)
        except Exception as exc:
            logger.warning("Could not live-index product id=%d: %s", product.id, exc)

    return ProductResponse.model_validate(product)


# ------------------------------------------------------------------
# DELETE /api/admin/products/{id}
# ------------------------------------------------------------------

@router.delete("/products/{product_id}", response_model=MessageResponse)
def delete_product(
    product_id: int,
    request: Request,
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Delete a product and remove its vector from the FAISS index."""
    product = db.query(Product).filter(Product.id == product_id).first()
    if product is None:
        raise HTTPException(status_code=404, detail=f"Product with id={product_id} not found.")

    db.delete(product)
    db.commit()
    invalidate_keyword_index()

    # Remove from live index
    faiss_service: FAISSService = request.app.state.faiss_service
    try:
        faiss_service.remove_vector(product_id)
    except Exception as exc:
        logger.warning("Could not remove vector for product id=%d: %s", product_id, exc)

    return MessageResponse(message=f"Product {product_id} deleted successfully.")


# ------------------------------------------------------------------
# POST /api/admin/embeddings/generate
# ------------------------------------------------------------------

@router.post("/embeddings/generate", response_model=MessageResponse)
def generate_embeddings(
    request: Request,
    db: Session = Depends(get_db),
) -> MessageResponse:
    """
    Regenerate the FAISS index for **all** products that have an image_url.

    This can take a while for large catalogs.
    """
    clip_service: CLIPService = request.app.state.clip_service
    faiss_service: FAISSService = request.app.state.faiss_service

    if not clip_service.is_ready:
        raise HTTPException(status_code=503, detail="CLIP model is not loaded yet.")

    products = db.query(Product).filter(Product.image_url.isnot(None)).all()
    if not products:
        raise HTTPException(status_code=404, detail="No products with images found.")

    embeddings_list: list = []
    ids_list: list = []
    failed = 0

    for product in products:
        try:
            emb = clip_service.encode_image(product.image_url)
            embeddings_list.append(emb)
            ids_list.append(product.id)
        except Exception as exc:
            logger.warning("Failed to encode product id=%d (%s): %s", product.id, product.image_url, exc)
            failed += 1

    if not embeddings_list:
        raise HTTPException(status_code=500, detail="Could not encode any product images.")

    embeddings = np.stack(embeddings_list).astype(np.float32)
    ids = np.array(ids_list, dtype=np.int64)

    faiss_service.build_index(embeddings, ids)
    faiss_service.save_index(settings.FAISS_INDEX_PATH)

    return MessageResponse(
        message=f"FAISS index rebuilt with {len(ids_list)} vectors ({failed} failed).",
        detail=f"Index saved to {settings.FAISS_INDEX_PATH}",
    )


# ------------------------------------------------------------------
# GET /api/admin/analytics
# ------------------------------------------------------------------

@router.get("/analytics", response_model=AnalyticsResponse)
def get_analytics(db: Session = Depends(get_db)) -> AnalyticsResponse:
    """Return aggregated search analytics."""

    # Total searches
    total_searches: int = db.query(func.count(SearchHistory.id)).scalar() or 0

    # Searches by type
    type_rows = (
        db.query(SearchHistory.search_type, func.count(SearchHistory.id))
        .group_by(SearchHistory.search_type)
        .all()
    )
    searches_by_type = {row[0]: row[1] for row in type_rows}

    # Top categories from results (join with products through result_ids)
    # Simpler approach: count categories of products that appear in results
    recent_history = (
        db.query(SearchHistory)
        .order_by(SearchHistory.timestamp.desc())
        .limit(200)
        .all()
    )

    category_counter: dict = {}
    for record in recent_history:
        if record.result_ids:
            try:
                pids = json.loads(record.result_ids)
                products = db.query(Product.category).filter(Product.id.in_(pids)).all()
                for (cat,) in products:
                    if cat:
                        category_counter[cat] = category_counter.get(cat, 0) + 1
            except (json.JSONDecodeError, TypeError):
                pass

    top_categories = sorted(
        [{"category": k, "count": v} for k, v in category_counter.items()],
        key=lambda x: x["count"],
        reverse=True,
    )[:10]

    # Recent searches (last 20)
    recent_records = (
        db.query(SearchHistory)
        .order_by(SearchHistory.timestamp.desc())
        .limit(20)
        .all()
    )
    recent_searches = []
    for r in recent_records:
        num_results = 0
        if r.result_ids:
            try:
                num_results = len(json.loads(r.result_ids))
            except (json.JSONDecodeError, TypeError):
                pass
        recent_searches.append(
            RecentSearch(
                id=r.id,
                search_type=r.search_type,
                query_text=r.query_text,
                timestamp=r.timestamp,
                num_results=num_results,
            )
        )

    return AnalyticsResponse(
        total_searches=total_searches,
        searches_by_type=searches_by_type,
        top_categories=top_categories,
        recent_searches=recent_searches,
    )
