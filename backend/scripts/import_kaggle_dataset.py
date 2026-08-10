"""
Kaggle Dataset Importer – downloads and imports product records from
the 'amazon-products-dataset-2023-1-4m-products' dataset.

Usage (from backend/ directory):
    python -m scripts.import_kaggle_dataset
"""

import csv
import os
import sys

# Ensure UTF-8 output on Windows
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

# Ensure backend package is on sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

# Auto-install kagglehub if not present
try:
    import kagglehub
except ImportError:
    print("Installing kagglehub package...")
    import subprocess
    subprocess.run([sys.executable, "-m", "pip", "install", "kagglehub"], check=True)
    import kagglehub

from app.database import SessionLocal, init_db
from app.models import Product
from scripts.generate_embeddings import main as rebuild_index


def load_categories(categories_path: str) -> dict:
    """Load categories map from csv file."""
    cat_map = {}
    print(f"Loading categories from: {categories_path}")
    with open(categories_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            cid = row.get("id")
            cname = row.get("category_name")
            if cid and cname:
                cat_map[cid] = cname
    return cat_map


def main() -> None:
    print("=" * 60)
    print("  Kaggle Amazon Dataset Importer (10,000 Products)")
    print("=" * 60)

    # 1. Download dataset
    print("\nDownloading dataset via kagglehub...")
    dataset_dir = kagglehub.dataset_download("asaniczka/amazon-products-dataset-2023-1-4m-products")
    print(f"Dataset downloaded to: {dataset_dir}")

    products_csv = os.path.join(dataset_dir, "amazon_products.csv")
    categories_csv = os.path.join(dataset_dir, "amazon_categories.csv")

    if not os.path.isfile(products_csv) or not os.path.isfile(categories_csv):
        print("Error: Missing csv files in downloaded dataset folder.")
        sys.exit(1)

    # 2. Load Categories mapping
    cat_map = load_categories(categories_csv)
    print(f"Mapped {len(cat_map)} categories.")

    # 3. Initialize DB and Session
    init_db()
    db = SessionLocal()

    target_count = 10000
    inserted = 0
    skipped = 0

    print(f"\nImporting up to {target_count} products into the database...")

    try:
        with open(products_csv, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            
            # Read line-by-line and seed database
            for row in reader:
                if inserted >= target_count:
                    break

                title = row.get("title")
                price_str = row.get("price")
                img_url = row.get("imgUrl")
                category_id = row.get("category_id")

                # Validation checks
                if not title or not img_url or not price_str:
                    skipped += 1
                    continue

                try:
                    price = float(price_str)
                    if price <= 0.0:
                        skipped += 1
                        continue
                except ValueError:
                    skipped += 1
                    continue

                # Category resolution
                category = cat_map.get(category_id, "Other")

                # Check duplicate in db
                exists = db.query(Product).filter(Product.name == title).first()
                if exists:
                    skipped += 1
                    continue

                product = Product(
                    name=title,
                    brand="Amazon",
                    category=category,
                    price=price,
                    description=f"Amazon product listed in '{category}' category. Rated {row.get('stars', '—')} stars.",
                    image_url=img_url
                )
                db.add(product)
                inserted += 1

                if inserted % 1000 == 0:
                    db.commit()
                    print(f"  -> Imported {inserted} products...")

            db.commit()

        print(f"\n✅ Import completed successfully!")
        print(f"   Inserted: {inserted} product(s)")
        print(f"   Skipped: {skipped} invalid/duplicate records")

        # 4. Rebuild embeddings
        print("\nRebuilding FAISS search index with new embeddings...")
        rebuild_index()

    except Exception as exc:
        db.rollback()
        print(f"\n❌ Error during import: {exc}")
        sys.exit(1)
    finally:
        db.close()


if __name__ == "__main__":
    main()
