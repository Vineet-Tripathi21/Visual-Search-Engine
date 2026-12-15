"""
Generate CLIP embeddings for every product in the database and build
a FAISS index.

Usage (from the backend/ directory):
    python -m scripts.generate_embeddings            # embed only products missing from the index
    python -m scripts.generate_embeddings --rebuild  # re-embed everything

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

# Ensure UTF-8 encoding on standard output for Windows console
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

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
        path_str = source
        # Normalize backslashes to forward slashes
        path_str = path_str.replace("\\", "/")
        # Strip leading slash if present for relative local paths
        if path_str.startswith("/uploads/"):
            path_str = path_str[1:]
        elif path_str.startswith("/backend/uploads/"):
            path_str = path_str[9:]  # strip /backend/
        elif path_str.startswith("backend/uploads/"):
            path_str = path_str[8:]  # strip backend/
        return Image.open(path_str).convert("RGB")


def main(rebuild: bool = False, chunk_size: int = 512) -> None:
    import concurrent.futures

    print("=" * 60)
    print("  CLIP Embedding Generator")
    print("=" * 60)

    init_db()
    db = SessionLocal()
    products = [(p.id, p.image_url) for p in db.query(Product).filter(Product.image_url.isnot(None))]
    db.close()

    index_path = settings.FAISS_INDEX_PATH
    faiss_svc = FAISSService()
    if rebuild:
        faiss_svc._index = None
    elif faiss_svc.load_index(index_path):
        have = faiss_svc.ids()
        products = [p for p in products if p[0] not in have]
        print(f"Index already has {len(have)} vectors.")
    print(f"\n{len(products)} product(s) to embed.\n")
    if not products:
        return

    clip = CLIPService()
    clip.load_model()

    def download_and_load(prod):
        try:
            return prod[0], load_image(prod[1])
        except Exception:
            return prod[0], None

    # Chunks keep memory flat; saving after each chunk means a rerun resumes where it stopped.
    added = failed = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=32) as executor, tqdm(total=len(products), unit="img") as bar:
        for start in range(0, len(products), chunk_size):
            embeddings, ids = [], []
            for prod_id, img in executor.map(download_and_load, products[start:start + chunk_size]):
                bar.update(1)
                if img is None:
                    failed += 1
                    continue
                try:
                    embeddings.append(clip.encode_image(img))
                    ids.append(prod_id)
                except Exception as exc:
                    failed += 1
                    tqdm.write(f"  ⚠ product_id={prod_id} FAILED: {exc}")
            if ids:
                faiss_svc.add_vectors(np.stack(embeddings), np.array(ids))
                faiss_svc.save_index(index_path)
                added += len(ids)

    print(f"\n✅ Added {added} vector(s), {failed} failed. Index now has {faiss_svc.total_vectors} vectors.")
    print(f"   Saved to: {os.path.abspath(index_path)}")


if __name__ == "__main__":
    main(rebuild="--rebuild" in sys.argv)
