"""
Seed the database with products from a JSON catalog file.

Usage (from the backend/ directory):
    python -m scripts.seed_database

Expected catalog location: data/catalog.json   (or ../data/catalog.json when
running from the scripts/ folder).

catalog.json format:
[
  {
    "name": "...",
    "brand": "...",
    "category": "...",
    "price": 29.99,
    "description": "...",
    "image_url": "https://..."
  },
  ...
]
"""

import json
import os
import sys

# Ensure UTF-8 encoding on standard output for Windows console
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

# Ensure the backend package is on sys.path when running as a script
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.database import SessionLocal, init_db
from app.models import Product


CATALOG_PATHS = [
    os.path.join("data", "catalog.json"),
    os.path.join(os.path.dirname(__file__), "..", "data", "catalog.json"),
]


def find_catalog() -> str:
    """Locate the catalog.json file."""
    for path in CATALOG_PATHS:
        abs_path = os.path.abspath(path)
        if os.path.isfile(abs_path):
            return abs_path
    raise FileNotFoundError(
        "catalog.json not found. Looked in:\n  " + "\n  ".join(os.path.abspath(p) for p in CATALOG_PATHS)
    )


def seed() -> None:
    """Read catalog.json and insert products into the database."""
    catalog_path = find_catalog()
    print(f"Reading catalog from: {catalog_path}")

    with open(catalog_path, "r", encoding="utf-8") as f:
        items = json.load(f)

    if not isinstance(items, list):
        print("Error: catalog.json must contain a JSON array of product objects.")
        sys.exit(1)

    print(f"Found {len(items)} product(s) in catalog.")

    # Initialise tables
    init_db()

    db = SessionLocal()
    try:
        inserted = 0
        skipped = 0
        for item in items:
            name = item.get("name")
            if not name:
                print(f"  ⚠ Skipping item with no name: {item}")
                skipped += 1
                continue

            # Check for duplicate by name + brand
            existing = (
                db.query(Product)
                .filter(Product.name == name, Product.brand == item.get("brand"))
                .first()
            )
            if existing:
                skipped += 1
                continue

            product = Product(
                name=name,
                brand=item.get("brand"),
                category=item.get("category"),
                price=item.get("price"),
                description=item.get("description"),
                image_url=item.get("image_url"),
            )
            db.add(product)
            inserted += 1

        db.commit()
        print(f"✅ Inserted {inserted} product(s), skipped {skipped} duplicate(s).")
    except Exception as exc:
        db.rollback()
        print(f"❌ Error during seeding: {exc}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed()
