import axios from 'axios'

/**
 * The Vite proxy rewrites /api → http://localhost:8000/api
 * Backend routes: /api/search/*, /api/products/*, /api/admin/*
 */
const API_BASE = import.meta.env.VITE_API_URL || ''

const client = axios.create({
  baseURL: API_BASE,
  timeout: 300000,  // 5 minutes - CLIP encoding is slow
  headers: {
    'Accept': 'application/json',
  },
})

// Request interceptor
// Admin routes need the X-Admin-Key header; ask once per browser tab.
client.interceptors.request.use(
  (config) => {
    if (config.url?.startsWith('/api/admin')) {
      let key = sessionStorage.getItem('adminKey')
      if (!key) {
        key = window.prompt('Admin API key') || ''
        if (key) sessionStorage.setItem('adminKey', key)
      }
      config.headers['X-Admin-Key'] = key
    }
    return config
  },
  (error) => Promise.reject(error)
)

// Response interceptor
client.interceptors.response.use(
  (response) => response,
  (error) => {
    const message =
      error.response?.data?.detail ||
      error.response?.data?.message ||
      error.message ||
      'An unexpected error occurred'

    // Drop a wrong admin key so the next admin call asks again
    if (error.response?.status === 401) sessionStorage.removeItem('adminKey')
    console.error('API Error:', message)
    return Promise.reject({ message, status: error.response?.status })
  }
)

// ============================================================
// Search Endpoints
// ============================================================

/**
 * Search for products by uploading an image
 */
export async function searchByImage(file, { topK = 10, category = null } = {}) {
  const formData = new FormData()
  formData.append('file', file)
  formData.append('top_k', topK)
  if (category) formData.append('category', category)
  const response = await client.post('/api/search/image', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return response.data
}

/**
 * Search with both image and text query (multimodal)
 */
export async function searchMultimodal(file, text, { imageWeight = 0.7, topK = 10, category = null } = {}) {
  const formData = new FormData()
  formData.append('file', file)
  formData.append('text', text)
  formData.append('image_weight', imageWeight)
  formData.append('top_k', topK)
  if (category) formData.append('category', category)
  const response = await client.post('/api/search/multimodal', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return response.data
}

/**
 * Search by text description only
 */
export async function searchByText(text, { topK = 10, category = null } = {}) {
  const formData = new FormData()
  formData.append('text', text)
  formData.append('top_k', topK)
  if (category) formData.append('category', category)
  const response = await client.post('/api/search/text', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return response.data
}

// ============================================================
// Product Endpoints
// ============================================================

/**
 * Get a single product by ID
 */
export async function getProduct(id) {
  const response = await client.get(`/api/products/${id}`)
  return response.data
}

/**
 * Get similar products by product ID
 */
export async function getSimilarProducts(id, limit = 8) {
  const response = await client.get(`/api/products/${id}/similar`, {
    params: { top_k: limit },
  })
  return response.data
}

/**
 * List products with optional filtering
 */
export async function getProducts(params = {}) {
  const response = await client.get('/api/products/', { params })
  return response.data
}

/**
 * Get total product count
 */
export async function getProductsCount() {
  const response = await client.get('/api/products/count')
  return response.data
}

/**
 * Get all unique categories
 */
export async function getCategories() {
  const response = await client.get('/api/products/categories')
  return response.data
}

// ============================================================
// Admin Endpoints
// ============================================================

/**
 * Delete a product by ID (admin)
 */
export async function deleteProduct(id) {
  const response = await client.delete(`/api/admin/products/${id}`)
  return response.data
}

/**
 * Add a new product (admin)
 */
export async function addProduct(formData) {
  const response = await client.post('/api/admin/products', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return response.data
}

/**
 * Regenerate all CLIP embeddings and rebuild FAISS index
 */
export async function generateEmbeddings() {
  const response = await client.post('/api/admin/embeddings/generate', null, {
    timeout: 300000, // 5 min timeout for large catalogs
  })
  return response.data
}

/**
 * Get search analytics / dashboard stats
 */
export async function getAnalytics() {
  const response = await client.get('/api/admin/analytics')
  return response.data
}

export default client
