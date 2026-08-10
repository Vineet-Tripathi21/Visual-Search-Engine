"""
Re-embed your catalog using the fine-tuned CLIP model and build a FAISS index.

Usage:
    python build_faiss_index.py --csv items.csv --model_dir clip_lora_finetuned --output catalog_index
"""

import argparse
import pandas as pd
import numpy as np
import torch
from PIL import Image
import open_clip
import faiss
from peft import PeftModel


def load_finetuned_model(model_name, pretrained_base, model_dir, device):
    model, _, preprocess = open_clip.create_model_and_transforms(model_name, pretrained=pretrained_base)
    try:
        model = PeftModel.from_pretrained(model, model_dir)
        print("Loaded LoRA adapter weights.")
    except Exception:
        state_dict = torch.load(f"{model_dir}.pt", map_location=device)
        model.load_state_dict(state_dict)
        print("Loaded full fine-tuned weights.")
    model = model.to(device)
    model.eval()
    return model, preprocess


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", required=True)
    parser.add_argument("--image_col", default="image_path")
    parser.add_argument("--id_col", default="id", help="Unique item ID column (used to map results back)")
    parser.add_argument("--model_name", default="ViT-B-32")
    parser.add_argument("--pretrained", default="openai")
    parser.add_argument("--model_dir", required=True, help="Path to fine-tuned model from training step")
    parser.add_argument("--output", default="catalog_index", help="Output prefix for .index and .npy files")
    parser.add_argument("--batch_size", type=int, default=64)
    args = parser.parse_args()

    device = "cuda" if torch.cuda.is_available() else "cpu"
    model, preprocess = load_finetuned_model(args.model_name, args.pretrained, args.model_dir, device)

    df = pd.read_csv(args.csv)
    if args.id_col not in df.columns:
        df[args.id_col] = df.index  # fallback: use row index as ID

    all_embeddings = []
    ids = []

    with torch.no_grad():
        for start in range(0, len(df), args.batch_size):
            batch_df = df.iloc[start:start + args.batch_size]
            images = []
            for _, row in batch_df.iterrows():
                try:
                    img = Image.open(row[args.image_col]).convert("RGB")
                    images.append(preprocess(img))
                except Exception as e:
                    print(f"Skipping {row[args.image_col]}: {e}")
                    continue
            if not images:
                continue

            batch_tensor = torch.stack(images).to(device)
            features = model.encode_image(batch_tensor)
            features = features / features.norm(dim=-1, keepdim=True)  # L2 normalize -- required for cosine/IP search
            all_embeddings.append(features.cpu().numpy())
            ids.extend(batch_df[args.id_col].tolist())

            print(f"Embedded {start + len(images)}/{len(df)}")

    embeddings = np.vstack(all_embeddings).astype("float32")

    # Build FAISS index using inner product (= cosine similarity, since vectors are normalized)
    dim = embeddings.shape[1]
    index = faiss.IndexFlatIP(dim)
    index.add(embeddings)

    faiss.write_index(index, f"{args.output}.index")
    np.save(f"{args.output}_ids.npy", np.array(ids))

    print(f"Indexed {index.ntotal} items.")
    print(f"Saved: {args.output}.index and {args.output}_ids.npy")


if __name__ == "__main__":
    main()
