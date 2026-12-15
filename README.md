# 🔍 AI-Powered Visual Product Search Engine

[![Python](https://img.shields.io/badge/Python-3.11-blue?logo=python)](https://www.python.org/)
[![React](https://img.shields.io/badge/React-18.3-61DAFB?logo=react)](https://react.dev/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.109-009688?logo=fastapi)](https://fastapi.tiangolo.com/)
[![PyTorch](https://img.shields.io/badge/PyTorch-2.0-EE4C2C?logo=pytorch)](https://pytorch.org/)
[![FAISS](https://img.shields.io/badge/FAISS-1.8-4B8BBE?logo=facebook)](https://github.com/facebookresearch/faiss)
[![License](https://img.shields.io/badge/License-MIT-green)](#license)

An AI-powered visual search engine that leverages **OpenCLIP** (ViT-B-32), **PEFT LoRA fine-tuning**, and **FAISS** (Facebook AI Similarity Search) to enable semantic image-based and hybrid text product discovery.

**▶ Live demo:** https://app-demo-xdge6qylmq9nvhkcagvnw6.streamlit.app/ (Streamlit version of the same search: 26.5k products, same LoRA model and ranking; the first load can take a minute while it wakes up)

---

## 🎯 Overview

This project demonstrates end-to-end machine learning in production:

1. **User uploads an image or types text** → Query is processed and encoded.
2. **LoRA Fine-tuned CLIP Model** → Converts input to a 512-dimensional semantic embedding.
3. **FAISS Index** → Performs exact similarity search over 44,000+ product vectors.
4. **Hybrid Ranker** → Merges whole-word keyword matches (from an in-memory word index) with CLIP vector cosine similarities.
5. **Results** → Returns top-K products sorted by relevance scores.

**Use cases:**
- E-commerce product discovery
- Fashion/style matching
- Visual search recommendation systems

---

## ✨ Key Features

| Feature | Description |
|---------|-------------|
| **Image Search** | Upload product images to find visually similar items (Google Lens mode) |
| **Hybrid Text Search** | Combines lexical keyword matching with CLIP semantic similarities for high-accuracy text lookups |
| **Model Fine-Tuning** | Fine-tune the CLIP vision & text towers on your custom database using LoRA (PEFT) |
| **Multimodal Search** | Combine image upload + text adjustments with live-influence weight controls |
| **Similar Products** | "More like this" from a product's stored image vector, no re-encoding (~9 ms) |
| **Real-time Processing** | Text and image search in under 20 ms on GPU (60–70 ms on CPU) over 44k products |
| **Dismissible Controls** | Interactive sliders and control panel dismiss automatically when clicking outside |
| **Responsive UI** | Beautiful modern glassmorphism web interface built with React & Tailwind CSS |

---

## 📊 Performance Metrics

| Metric | Value |
|--------|-------|
| **Catalog Size** | 44,129 Amazon products across 40 categories |
| **Encoded Images** | 44,108 vectors indexed (21 images could not be downloaded) |
| **Vector Dimensions** | 512-d (CLIP ViT-B/32) |
| **Search Time** (median, 44k products) | Text: 19 ms GPU / 61 ms CPU. Image: 18 ms GPU / 71 ms CPU. Image + text: 34 ms GPU. Similar products: 9 ms |
| **FAISS Index Size** | ~91 MB |
| **LoRA Adapter Weights**| ~4.9 MB (4 epochs on ~3,000 pairs: ~2.5 min on an RTX 4060 laptop GPU) |
| **Search Algorithm** | Exact brute-force inner product (`IndexFlatIP`), O(N) |
| **Database** | PostgreSQL 15+ / SQLite |

### Does the fine-tune help?

`evaluate_clip_lora.py` compares base CLIP with the LoRA adapter on the 299 rows the training script holds out (10% validation split, `random_state=42`). Recall@K = how often the correct match is in the top K.

| Task | Model | R@1 | R@5 | R@10 |
|------|-------|-----|-----|------|
| Text → Image | Base CLIP | 0.381 | 0.649 | 0.753 |
| Text → Image | **+ LoRA** | **0.435** | **0.756** | **0.886** |
| Image → Text | Base CLIP | 0.371 | 0.679 | 0.813 |
| Image → Text | **+ LoRA** | **0.452** | **0.793** | **0.906** |

The LoRA adapter puts the right product in the top 10 for 89% of text queries, up from 75%.

---

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────┐
│                   USER INTERFACE                     │
│  (React 18 + Vite - Drag & Drop, Live Sliders)      │
└────────────────────────┬────────────────────────────┘
                         │ (HTTP/REST)
                         ↓
┌─────────────────────────────────────────────────────┐
│              API LAYER (FastAPI)                     │
│  • /api/search/image        - Image search          │
│  • /api/search/text         - Text-only search      │
│  • /api/search/multimodal   - Image + Text search   │
│  • /api/products/*          - Product management    │
│  • /api/admin/*             - Admin operations      │
└────────────┬────────────────────────────┬───────────┘
             │                            │
             ↓                            ↓
    ┌─────────────────┐        ┌─────────────────────┐
    │  CLIP Service   │        │   Database Layer    │
    │ (PyTorch/LoRA)  │        │  (SQLAlchemy ORM)   │
    │ 512-d Encoding  │        │   PostgreSQL/SQLite │
    └────────┬────────┘        └─────────────────────┘
             │
             ↓
    ┌─────────────────┐
    │ FAISS Service   │
    │ Vector Search   │
    │ Exact (Flat IP) │
    └─────────────────┘
```

---

## 🚀 Quick Start

### Prerequisites
- **Python 3.11+**
- **Node.js 18+**
- **PostgreSQL 15+** OR **SQLite**
- **CUDA-Compatible GPU** (Highly recommended for LoRA training and embedding generation)

### Local Development Setup

**1. Clone Repository**
```bash
git clone https://github.com/Vineet-Tripathi21/Visual-Search-Engine.git
cd Visual-Search-Engine
```

**2. Backend Setup**
```bash
cd backend

# Create virtual environment
python -m venv venv

# Activate (Windows)
venv\Scripts\activate
# OR (macOS/Linux)
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Create .env file
cp .env.example .env
```

**3. Database Setup & Seeding**
```bash
# Create PostgreSQL database
psql -U postgres -c "CREATE DATABASE visual_search;"

# Option A: small sample catalog from data/catalog.json
python -m scripts.seed_database

# Option B: the full catalog from the Kaggle "Amazon Products 2023" dataset.
# Takes the 800 most-reviewed products from each of 30 shopping categories
# (watches, handbags, lamps, headphones, toys, ...) and embeds them.
python -m scripts.import_kaggle_dataset
# Pick your own mix:
python -m scripts.import_kaggle_dataset --per-category 500 --category "Backpacks" --category "Wall Art"
```

**4. Train Custom CLIP Model with LoRA (Optional)**
```bash
# Prepare a randomized dataset of 3,000 products
python -m scripts.prepare_training_data --limit 3000

# Train the model (LoRA adapter weights are saved to data/clip_lora_finetuned)
python ..\train_clip_lora.py --csv data/train_local.csv --image_col image_path --text_col text --epochs 4 --batch_size 32 --lr 5e-5 --output data/clip_lora_finetuned
```

**5. Evaluate the Fine-Tune (Optional)**
```bash
# Recall@K of base CLIP vs. the LoRA adapter on the held-out split
python ..\evaluate_clip_lora.py --csv data/train_local.csv --lora data/clip_lora_finetuned
```

**6. Build the FAISS Search Index**
```bash
# Embed every product that is not in the index yet
python -m scripts.generate_embeddings

# Re-embed everything (e.g. after retraining the LoRA adapter)
python -m scripts.generate_embeddings --rebuild
```
Images are downloaded and embedded in chunks of 512, and the index is saved after each chunk, so memory stays flat and an interrupted run picks up where it stopped. Embedding ~25k new products takes about 7 minutes on an RTX 4060.

**7. Start Backend**
```bash
# Start FastAPI server
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```
Backend API Docs: http://127.0.0.1:8000/docs

**8. Frontend Setup** (new terminal)
```bash
cd frontend
npm install
npm run dev
```
Frontend Web App: http://localhost:5173

**9. Run the Tests**
```bash
cd backend
pip install -r requirements-dev.txt
pytest tests -q
```
The tests use a fake CLIP model and a temporary SQLite database, so they run in about a second with no downloads. GitHub Actions runs them, a `pip-audit` dependency check and the frontend build on every push.

---

## 📂 Project Structure

```
Visual-Search-Engine/
├── backend/                    # FastAPI server
│   ├── app/
│   │   ├── main.py            # FastAPI app entry
│   │   ├── config.py          # Settings (from .env)
│   │   ├── database.py        # SQLAlchemy setup
│   │   ├── models.py          # ORM models
│   │   ├── schemas.py         # Pydantic schemas
│   │   ├── routers/           # API route handlers
│   │   └── services/          # Business logic
│   │       ├── clip_service.py      # Load OpenCLIP + LoRA Weights
│   │       ├── faiss_service.py     # Vector search index management
│   │       └── search_service.py    # Hybrid search orchestrator
│   ├── scripts/
│   │   ├── import_kaggle_dataset.py # Import a balanced catalog from the Kaggle dataset
│   │   ├── prepare_training_data.py # Query database & download images
│   │   ├── generate_embeddings.py   # Build / extend the FAISS index
│   │   └── export_streamlit_data.py # Export catalog + index for the Streamlit demo
│   ├── data/
│   │   └── clip_lora_finetuned/     # LoRA adapter checkpoint (.safetensors)
│   ├── tests/                       # pytest suite (fake CLIP, temp SQLite)
│   ├── requirements.txt             # Python dependencies
│   └── requirements-dev.txt         # Test dependencies
│
├── frontend/                   # React + Vite
│   ├── src/
│   │   ├── App.jsx            # Main app page
│   │   ├── components/        # UI components
│   │   │   └── FloatingSearchBar.jsx # Search bar + weights control
│   │   └── pages/             
│   │       └── Home.jsx       # Catalog dashboard
│   └── package.json
│
├── train_clip_lora.py         # PyTorch LoRA training script
├── evaluate_clip_lora.py      # Recall@K: base CLIP vs. LoRA
├── .github/workflows/ci.yml   # Tests, dependency audit, frontend build
└── README.md                  # This file
```

---

## 🔧 Configuration (.env)
```env
DATABASE_URL=postgresql://postgres:password@localhost:5432/visual_search
USE_OPEN_CLIP=True
CLIP_MODEL_NAME=ViT-B-32
CLIP_PRETRAINED_BASE=openai
CLIP_LORA_DIR=data/clip_lora_finetuned
FAISS_INDEX_PATH=data/faiss_index/catalog.index
UPLOAD_DIR=uploads
MAX_UPLOAD_SIZE_MB=10
# Required for /api/admin/* (sent as the X-Admin-Key header); empty disables the admin API.
# Generate one: python -c "import secrets; print(secrets.token_urlsafe(32))"
ADMIN_API_KEY=
```

## 🔒 Security
- **Admin API:** every `/api/admin/*` route needs the `X-Admin-Key` header. The admin dashboard asks for the key once per browser tab.
- **Uploads:** files are decoded with Pillow to confirm they are real images, capped at `MAX_UPLOAD_SIZE_MB`, and saved with the extension of their actual format, so nothing but images is served from `/uploads`.

---

## 🌐 Streamlit Demo

The [live demo](https://app-demo-xdge6qylmq9nvhkcagvnw6.streamlit.app/) lives in its own repo ([STREAMLIT-DEMO](https://github.com/Vineet-Tripathi21/STREAMLIT-DEMO)). It uses the same LoRA model and the same keyword-boosted ranking, with the catalog and index exported from this backend:

```bash
cd backend
python -m scripts.export_streamlit_data --limit 100000 --per-category 800 --dest_dir ../../streamlit_demo
```
`--per-category` caps each category so no single one dominates, and keeps `catalog.index` (~52 MB) under GitHub's 100 MB file limit. Commit `catalog.json` and `catalog.index` in the demo repo and push; Streamlit Cloud redeploys and reloads the new data.

---

## 🧠 How the Hybrid Search Works

### 1. The CLIP Core
CLIP maps **images and text into the same 512-dimensional vector space**. This allows us to compare natural language text strings against product catalog images.

### 2. Lexical / Keyword Matching
To prevent purely visual search from bringing up false positive items (such as game controllers when searching for the word "watch"), the orchestrator in [search_service.py](backend/app/services/search_service.py) does the following:
* Splits the search term into words and applies **lightweight plural stemming** (e.g. matching "watches" $\to$ "watch").
* Finds products whose name, category or description contain those **whole words** ("car" matches "cars" but not "card"), using an in-memory word index built at startup, so there is no database scan per search.
* Gives keyword-only matches their **real CLIP similarity** to the query, so they are ranked on the same scale as vector hits.

### 3. Combining Scores
The search service calculates the final score for each candidate:
$$\text{FinalScore} = \text{SemanticScore} + \text{KeywordBoost}$$
* **Category Match**: Adds a `+0.30` boost if the search term matches the product's category.
* **Title Match**: Adds up to `+0.15` boost scaled by token overlap (matching 2 out of 3 words gets a partial boost).
* **CLIP Ranker**: Among the keyword-matched products, the raw CLIP score determines the relative ordering (placing the most visually relevant items at the top).

---

## 🚀 Future Enhancements

- [x] **GPU Acceleration** - CUDA support for encoding and search
- [x] **Model Fine-tuning** - LoRA adapter custom training
- [x] **Hybrid Search** - Combining lexical keyword matching with CLIP semantic similarities
- [ ] **A/B Testing** - Compare different search weights and parameters
- [ ] **Caching Layer** - Redis caching for popular query results

---

## 🙏 Acknowledgments

- OpenAI CLIP - Contrastive Language-Image Pre-training
- Facebook Research - FAISS (Similarity Search)
- OpenCLIP & PEFT (LoRA) - Modern CLIP training and parameter-efficient fine-tuning
