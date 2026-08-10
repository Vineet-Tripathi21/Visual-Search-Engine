"""
Products router – CRUD-style read endpoints for the product catalog.
"""

import logging
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db
from app.models import Product
from app.schemas import ProductResponse, SearchImageResponse, SearchResult
from app.services.clip_service import CLIPService
from app.services.faiss_service import FAISSService
from app.services.search_service import SearchService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/products", tags=["Products"])


# ------------------------------------------------------------------
# GET /api/products/categories  (MUST be before /{id} to avoid clash)
# ------------------------------------------------------------------

@router.get("/categories", response_model=List[str])
def list_categories(db: Session = Depends(get_db)) -> List[str]:
    """Return a sorted list of unique product categories."""
    rows = (
        db.query(Product.category)
        .filter(Product.category.isnot(None))
        .distinct()
        .order_by(Product.category)
        .all()
    )
    return [row[0] for row in rows if row[0]]


# ------------------------------------------------------------------
# GET /api/products/
# ------------------------------------------------------------------

@router.get("/", response_model=List[ProductResponse])
def list_products(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=500),
    category: Optional[str] = Query(default=None),
    brand: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None, description="Search products by name"),
    db: Session = Depends(get_db),
) -> List[ProductResponse]:
    """
    List products with pagination, optional category / brand filter, and
    simple name search.
    """
    query = db.query(Product)

    if category:
        query = query.filter(func.lower(Product.category) == category.lower())
    if brand:
        query = query.filter(func.lower(Product.brand) == brand.lower())
    if search:
        query = query.filter(Product.name.ilike(f"%{search}%"))

    products = query.order_by(Product.id).offset(skip).limit(limit).all()
    return [ProductResponse.model_validate(p) for p in products]


# ------------------------------------------------------------------
# GET /api/products/count
# ------------------------------------------------------------------

@router.get("/count")
def get_products_count(db: Session = Depends(get_db)):
    """Return the total number of products in the database."""
    count = db.query(func.count(Product.id)).scalar() or 0
    return {"count": count}


# ------------------------------------------------------------------
# GET /api/products/{id}
# ------------------------------------------------------------------

@router.get("/{product_id}", response_model=ProductResponse)
def get_product(
    product_id: int,
    db: Session = Depends(get_db),
) -> ProductResponse:
    """Get a single product by its ID."""
    product = db.query(Product).filter(Product.id == product_id).first()
    if product is None:
        raise HTTPException(status_code=404, detail=f"Product with id={product_id} not found.")
    return ProductResponse.model_validate(product)


# ------------------------------------------------------------------
# GET /api/products/{id}/similar
# ------------------------------------------------------------------

@router.get("/{product_id}/similar", response_model=List[SearchResult])
def get_similar_products(
    product_id: int,
    request: Request,
    top_k: int = Query(default=10, ge=1, le=50),
    db: Session = Depends(get_db),
) -> List[SearchResult]:
    """
    Find products visually similar to the given product.

    Uses the product's catalog image, encodes it with CLIP, and queries
    the FAISS index.
    """
    clip_service: CLIPService = request.app.state.clip_service
    faiss_service: FAISSService = request.app.state.faiss_service

    if not clip_service.is_ready:
        raise HTTPException(status_code=503, detail="CLIP model is not loaded yet.")
    if not faiss_service.is_ready:
        raise HTTPException(status_code=503, detail="FAISS index is not loaded yet.")

    product = db.query(Product).filter(Product.id == product_id).first()
    if product is None:
        raise HTTPException(status_code=404, detail=f"Product with id={product_id} not found.")

    search_svc = SearchService(clip_service, faiss_service, db)
    results = search_svc.find_similar_products(product_id, top_k=top_k)
    return results
