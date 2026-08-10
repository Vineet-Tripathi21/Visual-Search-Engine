"""
Fine-tune CLIP on your own catalog using LoRA + contrastive loss.

Expected CSV columns (edit to match yours):
    image_path   - local path or URL to the product image
    text         - descriptive text ("black leather crossbody bag with gold buckle")

Usage:
    python train_clip_lora.py --csv items.csv --epochs 5 --batch_size 64
"""

import argparse
import pandas as pd
import torch
import torch.nn.functional as F
from torch.utils.data import Dataset, DataLoader
from PIL import Image
import open_clip
from peft import LoraConfig, get_peft_model


class CatalogDataset(Dataset):
    def __init__(self, df, preprocess, tokenizer, image_col="image_path", text_col="text"):
        self.df = df.reset_index(drop=True)
        self.preprocess = preprocess
        self.tokenizer = tokenizer
        self.image_col = image_col
        self.text_col = text_col

    def __len__(self):
        return len(self.df)

    def __getitem__(self, idx):
        row = self.df.iloc[idx]
        image = Image.open(row[self.image_col]).convert("RGB")
        image = self.preprocess(image)
        text = self.tokenizer([str(row[self.text_col])])[0]
        return image, text


def contrastive_loss(image_features, text_features, logit_scale):
    image_features = F.normalize(image_features, dim=-1)
    text_features = F.normalize(text_features, dim=-1)

    logits_per_image = logit_scale * image_features @ text_features.T
    logits_per_text = logits_per_image.T

    labels = torch.arange(len(image_features), device=image_features.device)
    loss_i = F.cross_entropy(logits_per_image, labels)
    loss_t = F.cross_entropy(logits_per_text, labels)
    return (loss_i + loss_t) / 2


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", required=True, help="Path to your CSV file")
    parser.add_argument("--image_col", default="image_path")
    parser.add_argument("--text_col", default="text")
    parser.add_argument("--model_name", default="ViT-B-32")
    parser.add_argument("--pretrained", default="openai")
    parser.add_argument("--epochs", type=int, default=5)
    parser.add_argument("--batch_size", type=int, default=64)
    parser.add_argument("--lr", type=float, default=1e-4)
    parser.add_argument("--val_split", type=float, default=0.1)
    parser.add_argument("--output", default="clip_lora_finetuned")
    args = parser.parse_args()

    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"Using device: {device}")

    # Load base CLIP model
    model, _, preprocess = open_clip.create_model_and_transforms(
        args.model_name, pretrained=args.pretrained
    )
    tokenizer = open_clip.get_tokenizer(args.model_name)
    model = model.to(device)

    # Apply LoRA to the attention projection layers
    lora_config = LoraConfig(
        r=8,
        lora_alpha=16,
        target_modules=["c_fc", "c_proj"],
        lora_dropout=0.05,
        bias="none",
    )
    try:
        model = get_peft_model(model, lora_config)
        model.print_trainable_parameters()
    except Exception as e:
        print(f"LoRA target modules didn't match this model's layer names ({e}).")
        print("Falling back to full fine-tuning of the last few layers only.")
        for name, param in model.named_parameters():
            param.requires_grad = "visual.transformer.resblocks.11" in name or "transformer.resblocks.11" in name

    # Load and split data
    df = pd.read_csv(args.csv)
    df = df.sample(frac=1, random_state=42).reset_index(drop=True)  # shuffle
    val_size = int(len(df) * args.val_split)
    train_df, val_df = df[val_size:], df[:val_size]
    print(f"Train rows: {len(train_df)}, Val rows: {len(val_df)}")

    train_dataset = CatalogDataset(train_df, preprocess, tokenizer, args.image_col, args.text_col)
    train_loader = DataLoader(train_dataset, batch_size=args.batch_size, shuffle=True, num_workers=4)

    optimizer = torch.optim.AdamW(filter(lambda p: p.requires_grad, model.parameters()), lr=args.lr)
    logit_scale = model.logit_scale.exp() if hasattr(model, "logit_scale") else torch.tensor(100.0).to(device)

    model.train()
    for epoch in range(args.epochs):
        total_loss = 0
        for images, texts in train_loader:
            images, texts = images.to(device), texts.to(device)

            optimizer.zero_grad()
            image_features = model.encode_image(images)
            text_features = model.encode_text(texts)

            loss = contrastive_loss(image_features, text_features, logit_scale)
            loss.backward()
            optimizer.step()
            total_loss += loss.item()

        avg_loss = total_loss / len(train_loader)
        print(f"Epoch {epoch + 1}/{args.epochs} - avg loss: {avg_loss:.4f}")

    # Save fine-tuned model
    model.save_pretrained(args.output) if hasattr(model, "save_pretrained") else torch.save(
        model.state_dict(), f"{args.output}.pt"
    )
    print(f"Saved fine-tuned model to {args.output}")


if __name__ == "__main__":
    main()
