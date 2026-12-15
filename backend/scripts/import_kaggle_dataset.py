"""
Kaggle Dataset Importer – downloads and imports product records from
the 'amazon-products-dataset-2023-1-4m-products' dataset.

Usage (from backend/ directory):
    python -m scripts.import_kaggle_dataset                      # default category mix
    python -m scripts.import_kaggle_dataset --per-category 500 --category "Backpacks"

Takes the most-reviewed products of each chosen category, so the catalog
stays balanced (reading the CSV top-down filled it with men's clothing).
"""

import argparse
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

import pandas as pd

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


# Visually distinct shopping categories (exact names from amazon_categories.csv).
DEFAULT_CATEGORIES = [
    "Men's Watches", "Women's Watches", "Women's Handbags", "Women's Clothing", "Women's Shoes",
    "Women's Jewelry", "Women's Accessories", "Men's Accessories", "Men's Shoes", "Backpacks", "Luggage",
    "Headphones & Earbuds", "Cell Phones & Accessories", "Camera & Photo", "Computers & Tablets",
    "Wearable Technology", "Televisions & Video Products", "Home Lighting & Ceiling Fans", "Furniture",
    "Kitchen & Dining", "Bedding", "Wall Art", "Toys & Games", "Stuffed Animals & Plush Toys",
    "Sports & Fitness", "Makeup", "Skin Care Products", "Perfumes & Fragrances", "Dog Supplies",
    "PlayStation 5 Consoles, Games & Accessories",
]


def main(argv=None) -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--category", action="append", help="Dataset category name (repeatable). Default: a broad shopping mix.")
    parser.add_argument("--per-category", type=int, default=800, help="Most-reviewed products to take per category")
    parser.add_argument("--no-embed", action="store_true", help="Skip embedding the new products")
    args = parser.parse_args(argv)
    wanted = args.category or DEFAULT_CATEGORIES

    print("=" * 60)
    print("  Kaggle Amazon Dataset Importer")
    print("=" * 60)

    print("\nDownloading dataset via kagglehub (cached after the first run)...")
    dataset_dir = kagglehub.dataset_download("asaniczka/amazon-products-dataset-2023-1-4m-products")
    products_csv = os.path.join(dataset_dir, "amazon_products.csv")
    categories_csv = os.path.join(dataset_dir, "amazon_categories.csv")
    if not os.path.isfile(products_csv) or not os.path.isfile(categories_csv):
        print("Error: Missing csv files in downloaded dataset folder.")
        sys.exit(1)

    cat_map = load_categories(categories_csv)
    name_to_id = {name: int(cid) for cid, name in cat_map.items()}
    unknown = [c for c in wanted if c not in name_to_id]
    if unknown:
        print(f"Error: unknown categories: {unknown}")
        sys.exit(1)

    df = pd.read_csv(products_csv, usecols=["title", "price", "imgUrl", "category_id", "stars", "reviews"])
    df = df[df.category_id.isin([name_to_id[c] for c in wanted]) & (df.price > 0) & df.title.notna() & df.imgUrl.notna()]
    df["title"] = df.title.str.slice(0, 500)  # Product.name is VARCHAR(500)
    df = df.drop_duplicates("title").sort_values("reviews", ascending=False)
    df = df.groupby("category_id").head(args.per_category)
    print(f"Selected {len(df)} products from {len(wanted)} categories.")

    init_db()
    db = SessionLocal()
    try:
        existing = {name for (name,) in db.query(Product.name)}
        inserted = 0
        for row in df.itertuples(index=False):
            if row.title in existing:
                continue
            category = cat_map[str(row.category_id)]
            db.add(Product(
                name=row.title,
                brand="Amazon",
                category=category,
                price=float(row.price),
                description=f"Amazon product listed in '{category}' category. Rated {row.stars} stars.",
                image_url=row.imgUrl,
            ))
            existing.add(row.title)
            inserted += 1
            if inserted % 1000 == 0:
                db.commit()
                print(f"  -> Imported {inserted} products...")
        db.commit()
        print(f"\n✅ Inserted {inserted} product(s); {len(df) - inserted} already existed.")
    except Exception as exc:
        db.rollback()
        print(f"\n❌ Error during import: {exc}")
        sys.exit(1)
    finally:
        db.close()

    if not args.no_embed:
        print("\nEmbedding new products into the FAISS index...")
        rebuild_index()


if __name__ == "__main__":
    main()
