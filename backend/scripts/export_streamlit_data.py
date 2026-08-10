"""
Export products from the local PostgreSQL database and copy the FAISS index
to the streamlit_demo folder.

Usage:
    python -m scripts.export_streamlit_data --limit 5000
"""

import argparse
import json
import os
import shutil
import sys

# Ensure backend package is importable
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.database import SessionLocal, init_db
from app.models import Product

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=20150, help="Maximum number of products to export (to avoid memory issues)")
    parser.add_argument("--dest_dir", default=r"c:\Users\Vineet\Desktop\streamlit_demo", help="Path to streamlit_demo directory")
    args = parser.parse_args()

    dest_dir = os.path.abspath(args.dest_dir)
    if not os.path.isdir(dest_dir):
        print(f"Error: Destination directory not found: {dest_dir}")
        sys.exit(1)

    print("=" * 60)
    print("  Streamlit Data Exporter")
    print("=" * 60)

    # 1. Fetch products from DB
    print("\nConnecting to database...")
    db = SessionLocal()
    try:
        # We query products that have an image URL
        query = db.query(Product).filter(Product.image_url.isnot(None))
        total_in_db = query.count()
        print(f"Total products with images in DB: {total_in_db}")

        print(f"Fetching up to {args.limit} products...")
        products = query.limit(args.limit).all()
        print(f"Fetched {len(products)} products.")

        # 2. Format as JSON list
        catalog_list = []
        for p in products:
            catalog_list.append({
                "id": p.id,
                "name": p.name,
                "brand": p.brand or "",
                "category": p.category or "",
                "price": float(p.price) if p.price is not None else 0.0,
                "description": p.description or "",
                "image_url": p.image_url
            })

        # 3. Write catalog.json to destination
        dest_catalog_path = os.path.join(dest_dir, "catalog.json")
        print(f"Writing catalog data to: {dest_catalog_path}")
        with open(dest_catalog_path, "w", encoding="utf-8") as f:
            json.dump(catalog_list, f, indent=2, ensure_ascii=False)
        print(f"[OK] Successfully wrote {len(catalog_list)} products to catalog.json.")

        # 4. Copy FAISS index
        src_index = os.path.join("data", "faiss_index", "catalog.index")
        if not os.path.isfile(src_index):
            # Try alternate path
            src_index = os.path.join(os.path.dirname(__file__), "..", "data", "faiss_index", "catalog.index")

        dest_index = os.path.join(dest_dir, "catalog.index")
        if os.path.isfile(src_index):
            print(f"Copying FAISS index from {src_index} to {dest_index}...")
            shutil.copy2(src_index, dest_index)
            print("[OK] Successfully copied FAISS index.")
        else:
            print(f"[WARNING] Warning: Could not find FAISS index at {src_index}. You may need to run generate_embeddings.py first.")

    except Exception as exc:
        print(f"[ERROR] Error during export: {exc}")
        sys.exit(1)
    finally:
        db.close()

if __name__ == "__main__":
    main()
