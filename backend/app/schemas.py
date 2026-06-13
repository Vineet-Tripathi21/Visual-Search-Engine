"""
Pydantic schemas for request / response validation.
"""

from datetime import datetime
from typing import List, Optional, Dict, Any

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Product schemas
# ---------------------------------------------------------------------------

class ProductBase(BaseModel):
    """Shared product fields."""

    name: str = Field(..., max_length=500)
    brand: Optional[str] = Field(None, max_length=200)
    category: Optional[str] = Field(None, max_length=200)
    price: Optional[float] = Field(None, ge=0)
    description: Optional[str] = None
    image_url: Optional[str] = Field(None, max_length=1000)


class ProductCreate(ProductBase):
    """Schema for creating a new product."""
    pass


class ProductResponse(ProductBase):
    """Schema returned to clients, includes DB-generated fields."""

    id: int
    created_at: datetime

    class Config:
        from_attributes = True  # SQLAlchemy compat (was orm_mode)


# ---------------------------------------------------------------------------
# Search schemas
# ---------------------------------------------------------------------------

class SearchResult(BaseModel):
    """A single search hit: the product plus its similarity score."""

    product: ProductResponse
    similarity_score: float = Field(..., ge=0, le=100, description="Similarity percentage 0-100")


class SearchImageResponse(BaseModel):
    """Response for an image-based or multimodal search."""

    results: List[SearchResult]
    search_id: int


class MultimodalSearchRequest(BaseModel):
    """Body schema reference – the actual data arrives as multipart form."""

    text: Optional[str] = None
    image_weight: float = Field(default=0.7, ge=0.0, le=1.0)


# ---------------------------------------------------------------------------
# Analytics schemas
# ---------------------------------------------------------------------------

class RecentSearch(BaseModel):
    """Lightweight representation of a past search."""

    id: int
    search_type: str
    query_text: Optional[str] = None
    timestamp: datetime
    num_results: int


class AnalyticsResponse(BaseModel):
    """Aggregated analytics for the admin dashboard."""

    total_searches: int
    searches_by_type: Dict[str, int]
    top_categories: List[Dict[str, Any]]
    recent_searches: List[RecentSearch]


# ---------------------------------------------------------------------------
# Generic helpers
# ---------------------------------------------------------------------------

class MessageResponse(BaseModel):
    """Generic JSON message."""

    message: str
    detail: Optional[str] = None
