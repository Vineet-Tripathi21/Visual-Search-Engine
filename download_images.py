"""
Download images from URLs listed in your CSV, save them locally,
and write a new CSV with local image paths (ready for train_clip_lora.py).

Usage:
    python download_images.py --csv items.csv --url_col image_url --output_dir images --output_csv items_local.csv
"""

import argparse
import os
import time
import hashlib
import requests
import pandas as pd
from concurrent.futures import ThreadPoolExecutor, as_completed


def guess_extension(url, content_type):
    for ext in [".jpg", ".jpeg", ".png", ".webp"]:
        if url.lower().split("?")[0].endswith(ext):
            return ext
    if content_type:
        if "jpeg" in content_type:
            return ".jpg"
        if "png" in content_type:
            return ".png"
        if "webp" in content_type:
            return ".webp"
    return ".jpg"  # fallback


def download_one(row_id, url, output_dir, timeout, retries):
    # Use a hash of the URL as filename to avoid collisions/weird characters
    safe_name = hashlib.md5(url.encode()).hexdigest()

    for attempt in range(retries):
        try:
            resp = requests.get(url, timeout=timeout, headers={"User-Agent": "Mozilla/5.0"})
            resp.raise_for_status()
            ext = guess_extension(url, resp.headers.get("Content-Type", ""))
            filepath = os.path.join(output_dir, f"{safe_name}{ext}")
            with open(filepath, "wb") as f:
                f.write(resp.content)
            return row_id, filepath, None
        except Exception as e:
            if attempt == retries - 1:
                return row_id, None, str(e)
            time.sleep(1)  # brief backoff before retry


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", required=True)
    parser.add_argument("--url_col", default="image_url", help="Column containing the image URL")
    parser.add_argument("--output_dir", default="images")
    parser.add_argument("--output_csv", default="items_local.csv")
    parser.add_argument("--workers", type=int, default=16, help="Parallel download threads")
    parser.add_argument("--timeout", type=int, default=15)
    parser.add_argument("--retries", type=int, default=3)
    parser.add_argument("--limit", type=int, default=None,
                         help="Only download the first N rows -- use this to test on a subset before running all 1.4M")
    parser.add_argument("--checkpoint_every", type=int, default=5000,
                         help="Write progress to output_csv every N successful downloads, so a crash doesn't lose everything")
    args = parser.parse_args()

    os.makedirs(args.output_dir, exist_ok=True)

    df = pd.read_csv(args.csv)
    if args.url_col not in df.columns:
        raise ValueError(f"Column '{args.url_col}' not found. Available columns: {list(df.columns)}")

    if args.limit:
        df = df.iloc[:args.limit].reset_index(drop=True)
        print(f"--limit set: only downloading first {args.limit} rows")

    # Resume support: skip rows whose file already exists on disk
    local_paths = [None] * len(df)
    already_done = 0
    for i, row in df.iterrows():
        safe_name = hashlib.md5(str(row[args.url_col]).encode()).hexdigest()
        for ext in [".jpg", ".jpeg", ".png", ".webp"]:
            candidate = os.path.join(args.output_dir, f"{safe_name}{ext}")
            if os.path.exists(candidate):
                local_paths[i] = candidate
                already_done += 1
                break

    remaining_idx = [i for i in range(len(df)) if local_paths[i] is None]
    if already_done:
        print(f"Resuming: {already_done} images already downloaded, {len(remaining_idx)} remaining.")

    errors = []
    completed = already_done

    print(f"Downloading {len(remaining_idx)} images with {args.workers} workers...")

    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        futures = {
            executor.submit(download_one, i, df.iloc[i][args.url_col], args.output_dir, args.timeout, args.retries): i
            for i in remaining_idx
        }
        for future in as_completed(futures):
            row_id, filepath, error = future.result()
            if filepath:
                local_paths[row_id] = filepath
            else:
                errors.append((row_id, error))
            completed += 1

            if completed % args.checkpoint_every == 0:
                df_checkpoint = df.copy()
                df_checkpoint["image_path"] = local_paths
                df_checkpoint[df_checkpoint["image_path"].notna()].to_csv(args.output_csv, index=False)
                print(f"  {completed}/{len(df)} done ({len(errors)} failed so far) -- checkpoint saved")
            elif completed % 500 == 0:
                print(f"  {completed}/{len(df)} done ({len(errors)} failed so far)")

    df["image_path"] = local_paths
    failed_df = df[df["image_path"].isna()]
    success_df = df[df["image_path"].notna()]

    success_df.to_csv(args.output_csv, index=False)

    print(f"\nDone. {len(success_df)} succeeded, {len(failed_df)} failed.")
    print(f"Saved: {args.output_csv} (use this for training)")

    if len(failed_df) > 0:
        failed_csv = args.output_csv.replace(".csv", "_failed.csv")
        failed_df.to_csv(failed_csv, index=False)
        print(f"Failed rows saved to: {failed_csv} (re-run this script pointed at that CSV to retry just these)")
        print("\nFirst few errors:")
        for row_id, error in errors[:5]:
            print(f"  row {row_id}: {error}")


if __name__ == "__main__":
    main()
