# API Reference

Complete documentation of all REST API endpoints.

## Base URL

```
http://localhost:8000
```

## 🔐 Authentication

Currently, the API is open (no authentication). For production, consider adding:
- API key authentication
- JWT tokens
- OAuth 2.0

## 📊 Response Format

All responses follow this format:

```json
{
  "status": "success",
  "message": "Optional message",
  "data": {...},
  "error": null
}
```

Error response:
```json
{
  "status": "error",
  "message": "Error description",
  "data": null,
  "error": "ERROR_CODE"
}
```

---

## 🔍 Search Endpoints

### 1. Search by Image

Search the catalog using an image file.

**Endpoint:**
```
POST /api/search/image
```

**Request:**
```
Content-Type: multipart/form-data

file: <image file>          (required, max 10MB)
top_k: 10                   (optional, 1-50, default: 10)
category: "shoes"           (optional, filter by category)
brand: "Nike"               (optional, filter by brand)
```

**cURL Example:**
```bash
curl -X POST http://localhost:8000/api/search/image \
  -F "file=@product.jpg" \
  -F "top_k=5" \
  -F "category=shoes"
```

**Response:**
```json
{
  "status": "success",
  "results": [
    {
      "id": 1,
      "name": "Leather Oxford Shoes",
      "brand": "Clarks",
      "category": "shoes",
      "price": 89.99,
      "image_url": "https://...",
      "similarity": 0.92,
      "description": "Classic leather oxford shoes"
    }
  ],
  "count": 5,
  "search_time_ms": 1250
}
```

**Status Codes:**
- `200` - Success
- `400` - Invalid parameters
- `413` - File too large
- `415` - Unsupported media type
- `500` - Server error

---

### 2. Search by Text

Search using natural language description.

**Endpoint:**
```
POST /api/search/text
```

**Request:**
```
Content-Type: application/x-www-form-urlencoded

text: "red leather shoes"   (required)
top_k: 10                   (optional, 1-50, default: 10)
category: "shoes"           (optional)
brand: "Nike"               (optional)
```

**cURL Example:**
```bash
curl -X POST http://localhost:8000/api/search/text \
  -d "text=red%20leather%20shoes" \
  -d "top_k=5" \
  -d "category=shoes"
```

**Response:** Same as image search

---

### 3. Multimodal Search (Image + Text)

Combine image and text for refined search.

**Endpoint:**
```
POST /api/search/multimodal
```

**Request:**
```
Content-Type: multipart/form-data

file: <image file>          (optional, max 10MB)
text: "red leather shoes"   (optional, but at least one required)
top_k: 10                   (optional, 1-50, default: 10)
image_weight: 0.7           (optional, 0.0-1.0, default: 0.7)
                            (0.7 = 70% image, 30% text)
category: "shoes"           (optional)
brand: "Nike"               (optional)
```

**cURL Example:**
```bash
curl -X POST http://localhost:8000/api/search/multimodal \
  -F "file=@product.jpg" \
  -F "text=similar red shoes" \
  -F "image_weight=0.7"
```

**Response:** Same as image search

---

## 📦 Product Endpoints

### 1. Get All Products

Retrieve all products with optional filtering.

**Endpoint:**
```
GET /api/products
```

**Query Parameters:**
```
category: "shoes"           (optional, filter by category)
brand: "Nike"               (optional, filter by brand)
page: 1                     (optional, page number, default: 1)
page_size: 20               (optional, items per page, default: 20)
sort_by: "name"             (optional, "name", "price", "brand")
order: "asc"                (optional, "asc" or "desc", default: "asc")
```

**cURL Example:**
```bash
curl "http://localhost:8000/api/products?category=shoes&page=1&page_size=10"
```

**Response:**
```json
{
  "status": "success",
  "products": [
    {
      "id": 1,
      "name": "Leather Oxford Shoes",
      "brand": "Clarks",
      "category": "shoes",
      "price": 89.99,
      "image_url": "https://...",
      "description": "Classic leather oxford shoes"
    }
  ],
  "total": 150,
  "page": 1,
  "page_size": 10,
  "total_pages": 15
}
```

---

### 2. Get Product by ID

Get detailed information about a specific product.

**Endpoint:**
```
GET /api/products/{product_id}
```

**cURL Example:**
```bash
curl http://localhost:8000/api/products/1
```

**Response:**
```json
{
  "status": "success",
  "product": {
    "id": 1,
    "name": "Leather Oxford Shoes",
    "brand": "Clarks",
    "category": "shoes",
    "price": 89.99,
    "image_url": "https://...",
    "description": "Classic leather oxford shoes",
    "created_at": "2024-01-15T10:30:00Z"
  }
}
```

**Status Codes:**
- `200` - Success
- `404` - Product not found
- `500` - Server error

---

### 3. Get Similar Products

Find products similar to a given product.

**Endpoint:**
```
GET /api/products/{product_id}/similar
```

**Query Parameters:**
```
top_k: 10                   (optional, 1-50, default: 10)
```

**cURL Example:**
```bash
curl "http://localhost:8000/api/products/1/similar?top_k=5"
```

**Response:**
```json
{
  "status": "success",
  "product_id": 1,
  "similar_products": [
    {
      "id": 5,
      "name": "Suede Oxford Shoes",
      "brand": "Cole Haan",
      "similarity": 0.87,
      "...": "..."
    }
  ],
  "count": 5
}
```

---

## 🔎 Search History Endpoints

### 1. Get Search History

Retrieve user's search history.

**Endpoint:**
```
GET /api/search-history
```

**Query Parameters:**
```
limit: 20                   (optional, max results, default: 20)
offset: 0                   (optional, pagination, default: 0)
```

**Response:**
```json
{
  "status": "success",
  "searches": [
    {
      "id": 1,
      "query_type": "text",
      "query": "red leather shoes",
      "results_count": 8,
      "timestamp": "2024-01-15T10:30:00Z"
    }
  ],
  "total": 45
}
```

---

### 2. Clear Search History

Delete all search history.

**Endpoint:**
```
DELETE /api/search-history
```

**Response:**
```json
{
  "status": "success",
  "message": "Search history cleared"
}
```

---

## 👨‍💼 Admin Endpoints

### 1. Get Dashboard Stats

**Endpoint:**
```
GET /api/admin/stats
```

**Response:**
```json
{
  "status": "success",
  "stats": {
    "total_products": 150,
    "total_searches": 1250,
    "avg_search_time_ms": 1200,
    "products_by_category": {
      "shoes": 45,
      "bags": 30,
      "accessories": 75
    },
    "most_searched": [
      "red shoes",
      "leather bag",
      "formal shoes"
    ]
  }
}
```

---

### 2. Seed Database

Populate database with sample products.

**Endpoint:**
```
POST /api/admin/seed
```

**Response:**
```json
{
  "status": "success",
  "message": "Database seeded with 150 products",
  "products_created": 150
}
```

---

### 3. Generate Embeddings

Generate FAISS embeddings for all products.

**Endpoint:**
```
POST /api/admin/generate-embeddings
```

**Response:**
```json
{
  "status": "success",
  "message": "Embeddings generated successfully",
  "processed": 133,
  "failed": 17,
  "index_size_mb": 2.2
}
```

---

## 🏥 Health & Monitoring

### 1. Health Check

**Endpoint:**
```
GET /api/health
```

**Response:**
```json
{
  "status": "ok",
  "timestamp": "2024-01-15T10:30:00Z",
  "version": "1.0.0"
}
```

---

### 2. Get Configuration

**Endpoint:**
```
GET /api/config
```

**Response:**
```json
{
  "status": "success",
  "config": {
    "app_name": "Visual Product Search API",
    "version": "1.0.0",
    "max_top_k": 50,
    "default_top_k": 10,
    "max_upload_size_mb": 10,
    "cors_origins": ["http://localhost:5173"]
  }
}
```

---

## ⚠️ Error Responses

### Common Errors

**400 Bad Request**
```json
{
  "status": "error",
  "message": "Invalid query parameters",
  "error": "INVALID_REQUEST"
}
```

**404 Not Found**
```json
{
  "status": "error",
  "message": "Product not found",
  "error": "NOT_FOUND"
}
```

**413 Payload Too Large**
```json
{
  "status": "error",
  "message": "File size exceeds maximum limit (10 MB)",
  "error": "FILE_TOO_LARGE"
}
```

**500 Internal Server Error**
```json
{
  "status": "error",
  "message": "An unexpected error occurred",
  "error": "INTERNAL_ERROR"
}
```

---

## 📈 Rate Limiting

Currently no rate limiting. For production, consider:

```
- 100 requests/minute per IP
- 10 requests/second per IP
- 1000 requests/hour per API key
```

---

## 🔄 Pagination

List endpoints support pagination:

```
GET /api/products?page=1&page_size=20

Headers:
X-Total-Count: 150
X-Page-Number: 1
X-Page-Size: 20
X-Total-Pages: 8
```

---

## 📡 Data Types

### Similarity Score
- Range: 0.0 to 1.0
- 0.0 = No similarity
- 1.0 = Identical
- Typical range: 0.4 to 0.95

### Timestamps
- Format: ISO 8601
- Example: `2024-01-15T10:30:00Z`
- Timezone: UTC

### Pagination
- Default page size: 20
- Max page size: 100

---

## 🔗 Integration Examples

### Python (requests)
```python
import requests

# Search by text
response = requests.post(
    'http://localhost:8000/api/search/text',
    data={
        'text': 'red leather shoes',
        'top_k': 5
    }
)
results = response.json()['results']
```

### JavaScript (fetch)
```javascript
// Search by image
const formData = new FormData()
formData.append('file', imageFile)
formData.append('top_k', 5)

const response = await fetch('http://localhost:8000/api/search/image', {
  method: 'POST',
  body: formData
})
const data = await response.json()
```

### cURL
```bash
# Get all products
curl http://localhost:8000/api/products?page=1&page_size=10
```

---

**For more examples, see the [Frontend Code](frontend/src/api/client.js)**
