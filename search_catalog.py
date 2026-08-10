"""
Search your catalog with text or an image, using the fine-tuned CLIP model + FAISS index.

Usage:
    python search_catalog.py --index catalog_index --text "red suede ankle boot" --top_k 10
    python search_catalog.py --index catalog_index --image query.jpg --top_k 10 --min_score 0.25
"""

import argparse
import numpy as np
import torch
from PIL import Image
import open_clip
import faiss
from peft import PeftModel


def load_finetuned_model(model_name, pretrained_base, model_dir, device):
    model, _, preprocess = open_clip.create_model_and_transforms(model_name, pretrained=pretrained_base)
    tokenizer = open_clip.get_tokenizer(model_name)
    try:
        model = PeftModel.from_pretrained(model, model_dir)
    except Exception:
        state_dict = torch.load(f"{model_dir}.pt", map_location=device)
        model.load_state_dict(state_dict)
    model = model.to(device)
    model.eval()
    return model, preprocess, tokenizer


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--index", required=True, help="Prefix used when saving the index (e.g. catalog_index)")
    parser.add_argument("--model_name", default="ViT-B-32")
    parser.add_argument("--pretrained", default="openai")
    parser.add_argument("--model_dir", required=True)
    parser.add_argument("--text", default=None, help="Text query")
    parser.add_argument("--image", default=None, help="Path to a query image")
    parser.add_argument("--top_k", type=int, default=10)
    parser.add_argument("--min_score", type=float, default=0.0,
                         help="Drop results below this cosine similarity (try 0.2-0.3 as a starting point)")
    args = parser.parse_args()

    if not args.text and not args.image:
        raise ValueError("Provide --text or --image to search with.")

    device = "cuda" if torch.cuda.is_available() else "cpu"
    model, preprocess, tokenizer = load_finetuned_model(args.model_name, args.pretrained, args.model_dir, device)

    index = faiss.read_index(f"{args.index}.index")
    ids = np.load(f"{args.index}_ids.npy", allow_pickle=True)

    with torch.no_grad():
        if args.text:
            tokens = tokenizer([args.text]).to(device)
            query_features = model.encode_text(tokens)
        else:
            img = Image.open(args.image).convert("RGB")
            img_tensor = preprocess(img).unsqueeze(0).to(device)
            query_features = model.encode_image(img_tensor)

        query_features = query_features / query_features.norm(dim=-1, keepdim=True)
        query_np = query_features.cpu().numpy().astype("float32")

    scores, indices = index.search(query_np, args.top_k)

    print(f"\nTop {args.top_k} results:")
    for rank, (idx, score) in enumerate(zip(indices[0], scores[0]), start=1):
        if idx == -1 or score < args.min_score:
            continue
        print(f"{rank}. item_id={ids[idx]}  score={score:.4f}")


if __name__ == "__main__":
    main()
