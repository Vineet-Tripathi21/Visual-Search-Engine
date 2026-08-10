# 🔍 AI-Powered Visual Product Search Engine

[![Python](https://img.shields.io/badge/Python-3.11-blue?logo=python)](https://www.python.org/)
[![React](https://img.shields.io/badge/React-18.3-61DAFB?logo=react)](https://react.dev/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.109-009688?logo=fastapi)](https://fastapi.tiangolo.com/)
[![PyTorch](https://img.shields.io/badge/PyTorch-2.0-EE4C2C?logo=pytorch)](https://pytorch.org/)
[![FAISS](https://img.shields.io/badge/FAISS-1.8-4B8BBE?logo=facebook)](https://github.com/facebookresearch/faiss)
[![License](https://img.shields.io/badge/License-MIT-green)](#license)

A production-ready AI-powered visual search engine that leverages **OpenCLIP** (ViT-B-32), **PEFT LoRA fine-tuning**, and **FAISS** (Facebook AI Similarity Search) to enable semantic image-based and hybrid text product discovery.

---

## 🎯 Overview

This project demonstrates end-to-end machine learning in production:

1. **User uploads an image or types text** → Query is processed and encoded.
2. **LoRA Fine-tuned CLIP Model** → Converts input to a 512-dimensional semantic embedding.
3. **FAISS Index** → Performs sub-millisecond similarity search on 19,000+ product vectors.
4. **Hybrid Ranker** → Merges SQL database keyword matches with CLIP vector cosine similarities.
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
| **Real-time Processing** | <100ms search latency on GPU for the entire catalog |
| **Dismissible Controls** | Interactive sliders and control panel dismiss automatically when clicking outside |
| **Responsive UI** | Beautiful modern glassmorphism web interface built with React & Tailwind CSS |

---

## 📊 Performance Metrics

| Metric | Value |
|--------|-------|
| **Catalog Size** | 20,150 products |
| **Encoded Images** | 19,027 vectors successfully indexed |
| **Vector Dimensions** | 512-d (CLIP ViT-B/32) |
| **Avg. Search Time** | ~1-2s (CPU), <100ms (GPU) |
| **FAISS Index Size** | ~38 MB |
| **LoRA Adapter Weights**| ~4.9 MB (trains in under 2 minutes on GPU) |
| **Search Algorithm** | O(1) with IndexFlatIP |
| **Database** | PostgreSQL 15+ / SQLite |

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
    │ O(1) Lookup     │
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

# Seed products from catalog
python -m scripts.seed_database
```

**4. Train Custom CLIP Model with LoRA (Optional)**
```bash
# Prepare a randomized dataset of 3,000 products
python -m scripts.prepare_training_data --limit 3000

# Train the model (LoRA adapter weights are saved to data/clip_lora_finetuned)
python ..\train_clip_lora.py --csv data/train_local.csv --image_col image_path --text_col text --epochs 4 --batch_size 32 --lr 5e-5 --output data/clip_lora_finetuned
```

**5. Build the FAISS Search Index**
```bash
# Generate CLIP embeddings for all 20,000 products using the new model weights
python -m scripts.generate_embeddings
```

**6. Start Backend**
```bash
# Start FastAPI server
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```
Backend API Docs: http://127.0.0.1:8000/docs

**7. Frontend Setup** (new terminal)
```bash
cd frontend
npm install
npm run dev
```
Frontend Web App: http://localhost:5173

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
│   │   ├── prepare_training_data.py # Query database & download images
│   │   └── generate_embeddings.py   # Build FAISS index
│   ├── data/
│   │   └── clip_lora_finetuned/     # LoRA adapter checkpoint (.safetensors)
│   └── requirements.txt             # Python dependencies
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
```

---

## 🧠 How the Hybrid Search Works

### 1. The CLIP Core
CLIP maps **images and text into the same 512-dimensional vector space**. This allows us to compare natural language text strings against product catalog images.

### 2. Lexical / Keyword Matching
To prevent purely visual search from bringing up false positive items (such as game controllers when searching for the word "watch"), the orchestrator in [search_service.py](file:///c:/Users/Vineet/Desktop/Amazon%20Project/backend/app/services/search_service.py) does the following:
* Splits the search term into tokens and applies **lightweight plural stemming** (e.g. matching "watches" $\to$ "watch").
* Queries the database using SQL `ILIKE` clauses on product categories and names.

### 3. Combining Scores
The search service calculates the final score for each candidate:
$$\text{FinalScore} = \text{SemanticScore} + \text{KeywordBoost}$$
* **Category Match**: Adds a `+0.30` boost if the search term matches the product's category.
* **Title Match**: Adds up to `+0.15` boost scaled by token overlap (matching 2 out of 3 words gets a partial boost).
* **CLIP Ranker**: Among the keyword-matched products, the raw CLIP score determines the relative ordering (placing the most visually relevant items at the top).

---

## 🚀 Future Enhancements

- [x] **GPU Acceleration** - CUDA support for <100ms latency
- [x] **Model Fine-tuning** - LoRA adapter custom training
- [x] **Hybrid Search** - Combining lexical keyword matching with CLIP semantic similarities
- [ ] **A/B Testing** - Compare different search weights and parameters
- [ ] **Caching Layer** - Redis caching for popular query results

---

## 🙏 Acknowledgments

- OpenAI CLIP - Contrastive Language-Image Pre-training
- Facebook Research - FAISS (Similarity Search)
- OpenCLIP & PEFT (LoRA) - Modern CLIP training and parameter-efficient fine-tuning
