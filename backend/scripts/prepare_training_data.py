import argparse
import csv
import os
import sys
import subprocess

# Ensure UTF-8 output on Windows
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

# Ensure backend package is on sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.database import SessionLocal
from app.models import Product

def main():
    parser = argparse.ArgumentParser(description="Export training data from db and download images.")
    parser.add_argument("--limit", type=int, default=1000, help="Number of products to train on")
    parser.add_argument("--output_dir", default="data/train_images", help="Directory to save downloaded images")
    args = parser.parse_args()

    print("=" * 60)
    print("  CLIP Training Data Preparer")
    print("=" * 60)

    print(f"Querying database for a random sample of up to {args.limit} products with downloadable image URLs...")
    db = SessionLocal()
    try:
        # Query a random sample of products that have HTTP URLs
        from sqlalchemy import func
        products = (
            db.query(Product)
            .filter(Product.image_url.like("http%"))
            .order_by(func.random())
            .limit(args.limit)
            .all()
        )
        print(f"Found {len(products)} products matching criteria.")
        
        if not products:
            print("No products found to export. Make sure database is seeded.")
            return

        # Ensure data folder exists
        os.makedirs("data", exist_ok=True)
        raw_csv_path = "data/train_raw.csv"
        local_csv_path = "data/train_local.csv"

        print(f"Writing raw data to {raw_csv_path}...")
        with open(raw_csv_path, "w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["image_url", "text"])
            for p in products:
                # Use name as descriptive text, combined with category
                text = p.name
                if p.category:
                    text = f"{p.name} ({p.category})"
                writer.writerow([p.image_url, text])
        
        print("Raw data exported successfully.")

        # Find python executable and download_images.py
        # download_images.py is in the root directory (one level up from backend)
        root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
        download_script = os.path.join(root_dir, "download_images.py")
        
        if not os.path.exists(download_script):
            download_script = os.path.join(os.getcwd(), "download_images.py")

        print(f"Running download_images.py from '{download_script}'...")
        
        cmd = [
            sys.executable,
            download_script,
            "--csv", raw_csv_path,
            "--url_col", "image_url",
            "--output_dir", args.output_dir,
            "--output_csv", local_csv_path,
            "--workers", "16"
        ]
        
        print(f"Running command: {' '.join(cmd)}")
        result = subprocess.run(cmd, check=True)
        print("\n✅ Image download process completed successfully!")
        print(f"   Training dataset is ready at: {os.path.abspath(local_csv_path)}")

    except Exception as e:
        print(f"❌ Error preparing training data: {e}")
        sys.exit(1)
    finally:
        db.close()

if __name__ == "__main__":
    main()
