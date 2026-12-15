# API Reference

The interactive, always-current reference is FastAPI's generated docs at **http://localhost:8000/docs** (OpenAPI JSON at `/openapi.json`). This page is a short summary.

Base URL: `http://localhost:8000`

## Search

All search endpoints take **multipart form data** and return:

```json
{
  "results": [
    {
      "product": { "id": 1, "name": "...", "brand": "...", "category": "...", "price": 89.99,
                   "description": "...", "image_url": "https://...", "created_at": "2026-12-15T10:00:00" },
      "similarity_score": 72.4
    }
  ],
  "search_id": 101
}
```

`similarity_score` is 0–100: CLIP similarity plus keyword boosts (see the README). Every search is saved to search history, and `search_id` is its row id. An optional `X-Session-Id` header is stored with it.

| Endpoint | Form fields |
|---|---|
| `POST /api/search/image` | `file` (image, required), `top_k` (1–50, default 10), `category` |
| `POST /api/search/text` | `text` (required), `top_k`, `category` |
| `POST /api/search/multimodal` | `file` (required), `text` (required), `image_weight` (0–1, default 0.7), `top_k`, `category` |

Uploads must be a real JPEG, PNG, WebP, GIF or BMP image no larger than `MAX_UPLOAD_SIZE_MB` (10 MB by default). Anything else gets a `400`.

```bash
curl -X POST http://localhost:8000/api/search/text -F "text=table lamp" -F "top_k=5"
curl -X POST http://localhost:8000/api/search/image -F "file=@shoe.jpg"
```

## Products

| Endpoint | Returns |
|---|---|
| `GET /api/products/?skip=0&limit=20&category=&brand=&search=` | List of products (`limit` 1–500, `search` matches the name) |
| `GET /api/products/count` | `{"count": 44129}` |
| `GET /api/products/categories` | List of category names |
| `GET /api/products/{id}` | One product, or `404` |
| `GET /api/products/{id}/similar?top_k=10` | List of `{product, similarity_score}`, using the product's stored image vector |

## Admin

Every `/api/admin/*` route needs the `X-Admin-Key` header to match `ADMIN_API_KEY`. A missing or wrong key gets `401`, and `503` means no key is configured.

| Endpoint | Does |
|---|---|
| `POST /api/admin/products` | Create a product (form: `name` required; `brand`, `category`, `price`, `description`, and an `image_url` or an `image` file). It is embedded and searchable right away. |
| `DELETE /api/admin/products/{id}` | Delete a product and its vector |
| `POST /api/admin/embeddings/generate` | Re-embed every product in one request. This is slow for large catalogs; prefer `python -m scripts.generate_embeddings`. |
| `GET /api/admin/analytics` | `total_searches`, `searches_by_type`, `top_categories`, `recent_searches` |

```bash
curl -H "X-Admin-Key: $ADMIN_API_KEY" http://localhost:8000/api/admin/analytics
```

## Health

`GET /health` returns:

```json
{"status": "ok", "clip_model_loaded": true, "faiss_index_loaded": true, "faiss_total_vectors": 44108}
```

## Errors

Errors use FastAPI's standard shape: `{"detail": "..."}`. A `422` lists the invalid fields.
