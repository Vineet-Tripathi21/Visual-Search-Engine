"""
Export products from the local PostgreSQL database and copy the FAISS index
to the streamlit_demo folder.

Usage:
    python -m scripts.export_streamlit_data --per-category 800
"""

import argparse
import json
import os
import shutil
import sys
import faiss
import numpy as np

# Ensure backend package is importable
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.database import SessionLocal, init_db
from app.models import Product

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=20150, help="Maximum number of products to export (to avoid memory issues)")
    parser.add_argument("--per-category", type=int, default=0, help="Cap products per category (0 = no cap) so one category can't dominate the demo")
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
        products = query.order_by(Product.id).all()
        if args.per_category:
            counts = {}
            capped = []
            for p in products:
                counts[p.category] = counts.get(p.category, 0) + 1
                if counts[p.category] <= args.per_category:
                    capped.append(p)
            products = capped
        products = products[:args.limit]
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

        # 4. Copy and slice FAISS index to match exported products
        src_index_path = os.path.join("data", "faiss_index", "catalog.index")
        if not os.path.isfile(src_index_path):
            src_index_path = os.path.join(os.path.dirname(__file__), "..", "data", "faiss_index", "catalog.index")

        dest_index_path = os.path.join(dest_dir, "catalog.index")
        if os.path.isfile(src_index_path):
            print(f"Loading base FAISS index from: {src_index_path}")
            src_index = faiss.read_index(src_index_path)
            
            # Extract and align vectors
            src_ids = faiss.vector_to_array(src_index.id_map)
            base_index = src_index.index
            
            # Map product_id -> vector sequential index in base index
            id_to_pos = {int(pid): i for i, pid in enumerate(src_ids)}
            
            # We want to build an index containing only vectors for the exported products
            exported_ids = {p["id"] for p in catalog_list}
            
            filtered_embeddings = []
            filtered_ids = []
            
            for pid in exported_ids:
                if pid in id_to_pos:
                    pos = id_to_pos[pid]
                    vec = base_index.reconstruct(pos)
                    filtered_embeddings.append(vec)
                    filtered_ids.append(pid)
            
            if filtered_embeddings:
                print(f"Building sliced FAISS index with {len(filtered_embeddings)} vectors (down from {src_index.ntotal})...")
                new_embeddings = np.stack(filtered_embeddings).astype(np.float32)
                new_ids = np.array(filtered_ids, dtype=np.int64)
                
                new_base_index = faiss.IndexFlatIP(512)
                new_index = faiss.IndexIDMap(new_base_index)
                new_index.add_with_ids(new_embeddings, new_ids)
                
                faiss.write_index(new_index, dest_index_path)
                print(f"[OK] Successfully built and wrote matching FAISS index to {dest_index_path}.")
            else:
                print("[WARNING] No products matched between the database export and FAISS index.")
        else:
            print(f"[WARNING] Could not find base FAISS index at {src_index_path}.")

    except Exception as exc:
        print(f"[ERROR] Error during export: {exc}")
        sys.exit(1)
    finally:
        db.close()

if __name__ == "__main__":
    main()
