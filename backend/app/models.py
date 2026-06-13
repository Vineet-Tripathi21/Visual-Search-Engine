"""
SQLAlchemy ORM models for the Visual Product Search Engine.
"""

from datetime import datetime, timezone

from sqlalchemy import Column, Integer, String, Float, Text, DateTime

from app.database import Base


class Product(Base):
    """Represents a product in the catalog."""

    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(500), nullable=False, index=True)
    brand = Column(String(200), nullable=True, index=True)
    category = Column(String(200), nullable=True, index=True)
    price = Column(Float, nullable=True)
    description = Column(Text, nullable=True)
    image_url = Column(String(1000), nullable=True)
    created_at = Column(
        DateTime, default=lambda: datetime.now(timezone.utc), nullable=False
    )

    def __repr__(self) -> str:
        return f"<Product(id={self.id}, name='{self.name}', brand='{self.brand}')>"


class SearchHistory(Base):
    """Tracks every search performed for analytics."""

    __tablename__ = "search_history"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    session_id = Column(String(100), nullable=True, index=True)
    search_type = Column(String(20), nullable=False)  # "image" | "multimodal"
    query_text = Column(Text, nullable=True)
    uploaded_image_path = Column(String(500), nullable=True)
    result_ids = Column(Text, nullable=True)  # JSON-encoded list of product ids
    similarity_scores = Column(Text, nullable=True)  # JSON-encoded list of scores
    timestamp = Column(
        DateTime, default=lambda: datetime.now(timezone.utc), nullable=False
    )

    def __repr__(self) -> str:
        return f"<SearchHistory(id={self.id}, type='{self.search_type}')>"
