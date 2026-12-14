"""
Measure whether the LoRA fine-tune beats base CLIP on held-out catalog rows.

Uses the same shuffle (random_state=42) and validation split as
train_clip_lora.py, so the evaluated rows were never seen in training.
Reports recall@K for text->image and image->text retrieval.

Usage (from backend/, where the CSV's image paths are relative to):
    python ../evaluate_clip_lora.py --csv data/train_local.csv --lora data/clip_lora_finetuned
"""

import argparse

import numpy as np
import open_clip
import pandas as pd
import torch
from peft import PeftModel
from PIL import Image


def recall_at_k(sims: np.ndarray, ks) -> dict:
    """sims[i, j] = similarity of query i to candidate j; candidate i is the right answer."""
    # Rank of the correct candidate = how many candidates score strictly higher.
    correct = np.diag(sims)[:, None]
    ranks = (sims > correct).sum(axis=1)
    return {k: float((ranks < k).mean()) for k in ks}


@torch.no_grad()
def embed(model, preprocess, tokenizer, df, image_col, text_col, device, batch_size=64):
    img_feats, txt_feats = [], []
    for start in range(0, len(df), batch_size):
        rows = df.iloc[start:start + batch_size]
        images = torch.stack([preprocess(Image.open(p).convert("RGB")) for p in rows[image_col]]).to(device)
        texts = tokenizer([str(t) for t in rows[text_col]]).to(device)
        img_feats.append(torch.nn.functional.normalize(model.encode_image(images), dim=-1).cpu())
        txt_feats.append(torch.nn.functional.normalize(model.encode_text(texts), dim=-1).cpu())
    return torch.cat(img_feats).numpy(), torch.cat(txt_feats).numpy()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", required=True)
    parser.add_argument("--lora", required=True, help="Directory with the LoRA adapter")
    parser.add_argument("--image_col", default="image_path")
    parser.add_argument("--text_col", default="text")
    parser.add_argument("--model_name", default="ViT-B-32")
    parser.add_argument("--pretrained", default="openai")
    parser.add_argument("--val_split", type=float, default=0.1, help="Must match training")
    args = parser.parse_args()

    device = "cuda" if torch.cuda.is_available() else "cpu"
    df = pd.read_csv(args.csv).sample(frac=1, random_state=42).reset_index(drop=True)
    val_df = df[: int(len(df) * args.val_split)]
    if len(val_df) == 0:
        raise SystemExit("Validation split is empty; check --csv and --val_split.")
    print(f"Evaluating on {len(val_df)} held-out rows (device: {device})\n")

    ks = (1, 5, 10)
    results = {}
    for label in ("base CLIP", "+ LoRA"):
        model, _, preprocess = open_clip.create_model_and_transforms(args.model_name, pretrained=args.pretrained)
        if label == "+ LoRA":
            model = PeftModel.from_pretrained(model, args.lora)
        model = model.to(device).eval()
        tokenizer = open_clip.get_tokenizer(args.model_name)
        img, txt = embed(model, preprocess, tokenizer, val_df, args.image_col, args.text_col, device)
        sims = txt @ img.T
        results[label] = {"text->image": recall_at_k(sims, ks), "image->text": recall_at_k(sims.T, ks)}

    for task in ("text->image", "image->text"):
        print(f"{task:<12}" + "".join(f"  R@{k:<4}" for k in ks))
        for label, r in results.items():
            print(f"{label:<12}" + "".join(f"  {r[task][k]:.3f}" for k in ks))
        print()


if __name__ == "__main__":
    # Self-check: a perfect diagonal gives recall 1.0 at every K.
    assert recall_at_k(np.eye(3), (1,)) == {1: 1.0}
    main()
