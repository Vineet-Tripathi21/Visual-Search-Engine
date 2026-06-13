"""
Generate CLIP embeddings for every product in the database and build
a FAISS index.

Usage (from the backend/ directory):
    python -m scripts.generate_embeddings

The script will:
1. Load the CLIP model.
2. Query all products that have an ``image_url``.
3. For each product, download the image (or load from local path) and
   compute a 512-d embedding.
4. Build a FAISS ``IndexIDMap(IndexFlatIP)`` index.
5. Save the index to ``data/faiss_index/catalog.index``.

Products whose images cannot be downloaded are skipped with a warning.
"""

import io
import os
import sys
from pathlib import Path

import numpy as np
import requests
from PIL import Image
from tqdm import tqdm

# Ensure backend package is importable
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.config import settings
from app.database import SessionLocal, init_db
from app.models import Product
from app.services.clip_service import CLIPService
from app.services.faiss_service import FAISSService


def load_image(source: str) -> Image.Image:
    """
    Load an image from a URL or local file path.

    Parameters
    ----------
    source : str
        An HTTP(S) URL or a local filesystem path.

    Returns
    -------
    PIL.Image.Image  (RGB)

    Raises
    ------
    Exception on download or decode failure.
    """
    if source.startswith("http://") or source.startswith("https://"):
        response = requests.get(source, timeout=15)
        response.raise_for_status()
        return Image.open(io.BytesIO(response.content)).convert("RGB")
    else:
        return Image.open(source).convert("RGB")


def main() -> None:
    print("=" * 60)
    print("  CLIP Embedding Generator")
    print("=" * 60)

    # 1. Init DB & load products
    init_db()
    db = SessionLocal()
    products = db.query(Product).filter(Product.image_url.isnot(None)).all()
    print(f"\nFound {len(products)} product(s) with image URLs.\n")

    if not products:
        print("Nothing to do – no products with images in the database.")
        db.close()
        return

    # 2. Load CLIP model
    clip = CLIPService()
    clip.load_model()

    # 3. Encode all images
    embeddings_list: list = []
    ids_list: list = []
    failed = 0

    for product in tqdm(products, desc="Encoding products", unit="img"):
        try:
            img = load_image(product.image_url)
            embedding = clip.encode_image(img)
            embeddings_list.append(embedding)
            ids_list.append(product.id)
        except Exception as exc:
            failed += 1
            tqdm.write(f"  ⚠ product_id={product.id} FAILED ({product.image_url}): {exc}")

    db.close()

    print(f"\nEncoded {len(embeddings_list)} / {len(products)} products ({failed} failed).\n")

    if not embeddings_list:
        print("❌ Could not encode any images. Aborting.")
        return

    # 4. Build FAISS index
    embeddings = np.stack(embeddings_list).astype(np.float32)
    ids = np.array(ids_list, dtype=np.int64)

    faiss_svc = FAISSService()
    faiss_svc.build_index(embeddings, ids)

    # 5. Save
    index_path = settings.FAISS_INDEX_PATH
    os.makedirs(os.path.dirname(index_path), exist_ok=True)
    faiss_svc.save_index(index_path)

    print(f"✅ FAISS index saved to: {os.path.abspath(index_path)}")
    print(f"   Vectors: {faiss_svc.total_vectors}")
    print(f"   Dimension: 512")


if __name__ == "__main__":
    main()
