import { useState, useEffect, useCallback } from 'react'
import {
  getProducts,
  getCategories,
  addProduct,
  deleteProduct,
  generateEmbeddings,
  getAnalytics,
} from '../api/client.js'
import './AdminDashboard.css'

function AdminDashboard() {
  const [activeTab, setActiveTab] = useState('products')
  const [products, setProducts] = useState([])
  const [categories, setCategories] = useState([])
  const [analytics, setAnalytics] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [toast, setToast] = useState(null)

  // Products tab state
  const [page, setPage] = useState(0)
  const [searchQuery, setSearchQuery] = useState('')
  const [categoryFilter, setCategoryFilter] = useState('')
  const [totalProducts, setTotalProducts] = useState(0)
  const PAGE_SIZE = 20

  // Add product form state
  const [formData, setFormData] = useState({
    name: '',
    brand: '',
    category: '',
    price: '',
    description: '',
    image_url: '',
  })
  const [formSubmitting, setFormSubmitting] = useState(false)

  // Embeddings state
  const [embeddingsGenerating, setEmbeddingsGenerating] = useState(false)
  const [embeddingsProgress, setEmbeddingsProgress] = useState('')

  // Delete confirmation
  const [deleteConfirm, setDeleteConfirm] = useState(null)

  const showToast = useCallback((message, type = 'success') => {
    setToast({ message, type })
    setTimeout(() => setToast(null), 4000)
  }, [])

  const fetchProducts = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const params = {
        skip: page * PAGE_SIZE,
        limit: PAGE_SIZE,
      }
      if (categoryFilter) params.category = categoryFilter
      const data = await getProducts(params)
      const items = Array.isArray(data) ? data : data.products || data.items || []
      setProducts(items)
      setTotalProducts(data.total || items.length)
    } catch (err) {
      setError('Failed to load products')
      setProducts([])
    } finally {
      setLoading(false)
    }
  }, [page, categoryFilter])

  const fetchCategories = useCallback(async () => {
    try {
      const data = await getCategories()
      const cats = Array.isArray(data) ? data : data.categories || []
      setCategories(cats)
    } catch {
      setCategories([])
    }
  }, [])

  const fetchAnalytics = useCallback(async () => {
    try {
      const data = await getAnalytics()
      setAnalytics(data)
    } catch {
      setAnalytics(null)
    }
  }, [])

  useEffect(() => {
    fetchCategories()
  }, [fetchCategories])

  useEffect(() => {
    if (activeTab === 'products') fetchProducts()
    if (activeTab === 'analytics') fetchAnalytics()
  }, [activeTab, fetchProducts, fetchAnalytics])

  const handleDeleteProduct = async (id) => {
    try {
      await deleteProduct(id)
      showToast('Product deleted successfully')
      setDeleteConfirm(null)
      fetchProducts()
    } catch {
      showToast('Failed to delete product', 'error')
    }
  }

  const handleAddProduct = async (e) => {
    e.preventDefault()
    if (!formData.name || !formData.price) {
      showToast('Name and price are required', 'error')
      return
    }
    setFormSubmitting(true)
    try {
      const payload = new FormData()
      Object.entries(formData).forEach(([key, value]) => {
        if (value) payload.append(key, value)
      })
      await addProduct(payload)
      showToast('Product added successfully!')
      setFormData({
        name: '',
        brand: '',
        category: '',
        price: '',
        description: '',
        image_url: '',
      })
      setActiveTab('products')
      fetchProducts()
    } catch {
      showToast('Failed to add product', 'error')
    } finally {
      setFormSubmitting(false)
    }
  }

  const handleGenerateEmbeddings = async () => {
    setEmbeddingsGenerating(true)
    setEmbeddingsProgress('Starting embedding generation...')
    try {
      const result = await generateEmbeddings()
      setEmbeddingsProgress('')
      showToast(
        `Embeddings generated! ${result.total_indexed || result.processed || 'All'} products indexed.`
      )
    } catch {
      showToast('Failed to generate embeddings', 'error')
      setEmbeddingsProgress('')
    } finally {
      setEmbeddingsGenerating(false)
    }
  }

  const handleFormChange = (e) => {
    const { name, value } = e.target
    setFormData((prev) => ({ ...prev, [name]: value }))
  }

  const filteredProducts = searchQuery
    ? products.filter(
        (p) =>
          p.name?.toLowerCase().includes(searchQuery.toLowerCase()) ||
          p.brand?.toLowerCase().includes(searchQuery.toLowerCase())
      )
    : products

  const totalPages = Math.ceil(totalProducts / PAGE_SIZE)

  return (
    <div className="admin">
      <div className="container">
        {/* Header */}
        <div className="admin__header">
          <div>
            <h1 className="admin__title">
              Admin <span className="gradient-text">Dashboard</span>
            </h1>
            <p className="admin__subtitle">
              Manage products, search index, and view analytics
            </p>
          </div>
          <button
            className={`btn ${embeddingsGenerating ? 'btn-secondary' : 'btn-primary'} btn-lg`}
            onClick={handleGenerateEmbeddings}
            disabled={embeddingsGenerating}
            aria-label="Rebuild search index"
            title="Scans all product images and rebuilds the search index so visual search results stay accurate. Run this after adding or changing products."
          >
            {embeddingsGenerating ? (
              <>
                <span className="admin__spinner" />
                Generating...
              </>
            ) : (
              <>
                <svg
                  width="18"
                  height="18"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                >
                  <path d="M21 12a9 9 0 1 1-6.219-8.56" />
                </svg>
                Regenerate Embeddings
              </>
            )}
          </button>
        </div>

        {embeddingsProgress && (
          <div className="admin__progress-bar">
            <div className="admin__progress-bar-fill" />
            <span className="admin__progress-text">{embeddingsProgress}</span>
          </div>
        )}

        {/* Tab Navigation */}
        <div className="admin__tabs">
          {['products', 'add', 'analytics'].map((tab) => (
            <button
              key={tab}
              className={`admin__tab ${activeTab === tab ? 'admin__tab--active' : ''}`}
              onClick={() => setActiveTab(tab)}
            >
              {tab === 'products' && (
                <svg
                  width="16"
                  height="16"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                >
                  <path d="M20.59 13.41l-7.17 7.17a2 2 0 0 1-2.83 0L2 12V2h10l8.59 8.59a2 2 0 0 1 0 2.82z" />
                  <line x1="7" y1="7" x2="7.01" y2="7" />
                </svg>
              )}
              {tab === 'add' && (
                <svg
                  width="16"
                  height="16"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                >
                  <circle cx="12" cy="12" r="10" />
                  <line x1="12" y1="8" x2="12" y2="16" />
                  <line x1="8" y1="12" x2="16" y2="12" />
                </svg>
              )}
              {tab === 'analytics' && (
                <svg
                  width="16"
                  height="16"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                >
                  <line x1="18" y1="20" x2="18" y2="10" />
                  <line x1="12" y1="20" x2="12" y2="4" />
                  <line x1="6" y1="20" x2="6" y2="14" />
                </svg>
              )}
              {tab === 'products'
                ? 'Products'
                : tab === 'add'
                  ? 'Add Product'
                  : 'Analytics'}
            </button>
          ))}
        </div>

        {/* Products Tab */}
        {activeTab === 'products' && (
          <div className="admin__panel animate-fade-in-up">
            <div className="admin__toolbar">
              <div className="admin__search-wrapper">
                <svg
                  className="admin__search-icon"
                  width="16"
                  height="16"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                >
                  <circle cx="11" cy="11" r="8" />
                  <line x1="21" y1="21" x2="16.65" y2="16.65" />
                </svg>
                <input
                  type="text"
                  className="input admin__search-input"
                  placeholder="Search products..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  aria-label="Search products"
                />
              </div>
              <select
                className="input select admin__category-select"
                value={categoryFilter}
                onChange={(e) => {
                  setCategoryFilter(e.target.value)
                  setPage(0)
                }}
                aria-label="Filter by category"
              >
                <option value="">All Categories</option>
                {categories.map((cat) => (
                  <option key={typeof cat === 'string' ? cat : cat.name} value={typeof cat === 'string' ? cat : cat.name}>
                    {typeof cat === 'string' ? cat : cat.name}
                  </option>
                ))}
              </select>
            </div>

            {loading ? (
              <div className="admin__loading">
                <div className="admin__spinner admin__spinner--lg" />
                <p>Loading products...</p>
              </div>
            ) : error ? (
              <div className="admin__error">
                <p>{error}</p>
                <button className="btn btn-primary" onClick={fetchProducts}>
                  Retry
                </button>
              </div>
            ) : (
              <>
                <div className="admin__table-wrapper">
                  <table className="admin__table">
                    <thead>
                      <tr>
                        <th>Image</th>
                        <th>Name</th>
                        <th>Brand</th>
                        <th>Category</th>
                        <th>Price</th>
                        <th>Actions</th>
                      </tr>
                    </thead>
                    <tbody>
                      {filteredProducts.length === 0 ? (
                        <tr>
                          <td colSpan="6" className="admin__empty-cell">
                            No products found
                          </td>
                        </tr>
                      ) : (
                        filteredProducts.map((product) => (
                          <tr key={product.id}>
                            <td>
                              <div className="admin__product-img-wrapper">
                                <img
                                  src={product.image_url}
                                  alt={product.name}
                                  className="admin__product-img"
                                  loading="lazy"
                                  onError={(e) => {
                                    e.target.src =
                                      'data:image/svg+xml,<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="%2364748b" stroke-width="1.5"><rect x="3" y="3" width="18" height="18" rx="3"/><circle cx="8.5" cy="8.5" r="1.5"/><path d="M21 15L16 10L5 21"/></svg>'
                                  }}
                                />
                              </div>
                            </td>
                            <td>
                              <span className="admin__product-name">{product.name}</span>
                            </td>
                            <td>
                              <span className="admin__product-brand">{product.brand || '—'}</span>
                            </td>
                            <td>
                              <span className="badge badge-primary">{product.category || '—'}</span>
                            </td>
                            <td>
                              <span className="admin__product-price">
                                ${parseFloat(product.price || 0).toFixed(2)}
                              </span>
                            </td>
                            <td>
                              {deleteConfirm === product.id ? (
                                <div className="admin__delete-confirm">
                                  <button
                                    className="btn btn-danger btn-sm"
                                    onClick={() => handleDeleteProduct(product.id)}
                                  >
                                    Confirm
                                  </button>
                                  <button
                                    className="btn btn-ghost btn-sm"
                                    onClick={() => setDeleteConfirm(null)}
                                  >
                                    Cancel
                                  </button>
                                </div>
                              ) : (
                                <button
                                  className="btn btn-ghost btn-sm admin__delete-btn"
                                  onClick={() => setDeleteConfirm(product.id)}
                                  aria-label={`Delete ${product.name}`}
                                >
                                  <svg
                                    width="16"
                                    height="16"
                                    viewBox="0 0 24 24"
                                    fill="none"
                                    stroke="currentColor"
                                    strokeWidth="2"
                                    strokeLinecap="round"
                                    strokeLinejoin="round"
                                  >
                                    <path d="M3 6h18" />
                                    <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6" />
                                    <path d="M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" />
                                  </svg>
                                </button>
                              )}
                            </td>
                          </tr>
                        ))
                      )}
                    </tbody>
                  </table>
                </div>

                {totalPages > 1 && (
                  <div className="admin__pagination">
                    <button
                      className="btn btn-secondary btn-sm"
                      disabled={page === 0}
                      onClick={() => setPage((p) => Math.max(0, p - 1))}
                    >
                      ← Previous
                    </button>
                    <span className="admin__page-info">
                      Page {page + 1} of {totalPages}
                    </span>
                    <button
                      className="btn btn-secondary btn-sm"
                      disabled={page >= totalPages - 1}
                      onClick={() => setPage((p) => p + 1)}
                    >
                      Next →
                    </button>
                  </div>
                )}
              </>
            )}
          </div>
        )}

        {/* Add Product Tab */}
        {activeTab === 'add' && (
          <div className="admin__panel animate-fade-in-up">
            <h2 className="admin__panel-title">Add New Product</h2>
            <form className="admin__form" onSubmit={handleAddProduct}>
              <div className="admin__form-grid">
                <div className="admin__form-group">
                  <label className="label" htmlFor="product-name">
                    Product Name *
                  </label>
                  <input
                    id="product-name"
                    type="text"
                    name="name"
                    className="input"
                    value={formData.name}
                    onChange={handleFormChange}
                    placeholder="e.g., Classic White Sneakers"
                    required
                  />
                </div>

                <div className="admin__form-group">
                  <label className="label" htmlFor="product-brand">
                    Brand
                  </label>
                  <input
                    id="product-brand"
                    type="text"
                    name="brand"
                    className="input"
                    value={formData.brand}
                    onChange={handleFormChange}
                    placeholder="e.g., Nike"
                  />
                </div>

                <div className="admin__form-group">
                  <label className="label" htmlFor="product-category">
                    Category
                  </label>
                  <select
                    id="product-category"
                    name="category"
                    className="input select"
                    value={formData.category}
                    onChange={handleFormChange}
                  >
                    <option value="">Select category</option>
                    {categories.map((cat) => (
                      <option key={typeof cat === 'string' ? cat : cat.name} value={typeof cat === 'string' ? cat : cat.name}>
                        {typeof cat === 'string' ? cat : cat.name}
                      </option>
                    ))}
                    <option value="Other">Other</option>
                  </select>
                </div>

                <div className="admin__form-group">
                  <label className="label" htmlFor="product-price">
                    Price (USD) *
                  </label>
                  <input
                    id="product-price"
                    type="number"
                    name="price"
                    className="input"
                    value={formData.price}
                    onChange={handleFormChange}
                    placeholder="0.00"
                    min="0"
                    step="0.01"
                    required
                  />
                </div>

                <div className="admin__form-group admin__form-group--full">
                  <label className="label" htmlFor="product-image-url">
                    Image URL
                  </label>
                  <input
                    id="product-image-url"
                    type="url"
                    name="image_url"
                    className="input"
                    value={formData.image_url}
                    onChange={handleFormChange}
                    placeholder="https://example.com/image.jpg"
                  />
                </div>

                <div className="admin__form-group admin__form-group--full">
                  <label className="label" htmlFor="product-description">
                    Description
                  </label>
                  <textarea
                    id="product-description"
                    name="description"
                    className="input textarea"
                    value={formData.description}
                    onChange={handleFormChange}
                    placeholder="Product description..."
                    rows="4"
                  />
                </div>
              </div>

              {formData.image_url && (
                <div className="admin__image-preview">
                  <p className="label">Image Preview</p>
                  <img
                    src={formData.image_url}
                    alt="Preview"
                    className="admin__preview-img"
                    onError={(e) => {
                      e.target.style.display = 'none'
                    }}
                  />
                </div>
              )}

              <div className="admin__form-actions">
                <button
                  type="submit"
                  className="btn btn-primary btn-lg"
                  disabled={formSubmitting}
                >
                  {formSubmitting ? (
                    <>
                      <span className="admin__spinner" />
                      Adding...
                    </>
                  ) : (
                    <>
                      <svg
                        width="18"
                        height="18"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="2"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                      >
                        <line x1="12" y1="5" x2="12" y2="19" />
                        <line x1="5" y1="12" x2="19" y2="12" />
                      </svg>
                      Add Product
                    </>
                  )}
                </button>
                <button
                  type="button"
                  className="btn btn-secondary btn-lg"
                  onClick={() =>
                    setFormData({
                      name: '',
                      brand: '',
                      category: '',
                      price: '',
                      description: '',
                      image_url: '',
                    })
                  }
                >
                  Clear Form
                </button>
              </div>
            </form>
          </div>
        )}

        {/* Analytics Tab */}
        {activeTab === 'analytics' && (
          <div className="admin__panel animate-fade-in-up">
            <h2 className="admin__panel-title">Search Analytics</h2>

            {analytics ? (
              <>
                <div className="admin__stats-grid">
                  <div className="admin__stat-card">
                    <div className="admin__stat-card-icon admin__stat-card-icon--primary">
                      <svg
                        width="24"
                        height="24"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="2"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                      >
                        <circle cx="11" cy="11" r="8" />
                        <line x1="21" y1="21" x2="16.65" y2="16.65" />
                      </svg>
                    </div>
                    <div className="admin__stat-card-info">
                      <span className="admin__stat-card-value">
                        {analytics.total_searches || 0}
                      </span>
                      <span className="admin__stat-card-label">Total Searches</span>
                    </div>
                  </div>

                  <div className="admin__stat-card">
                    <div className="admin__stat-card-icon admin__stat-card-icon--cyan">
                      <svg
                        width="24"
                        height="24"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="2"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                      >
                        <rect x="3" y="3" width="18" height="18" rx="3" />
                        <circle cx="8.5" cy="8.5" r="1.5" />
                        <path d="M21 15L16 10L5 21" />
                      </svg>
                    </div>
                    <div className="admin__stat-card-info">
                      <span className="admin__stat-card-value">
                        {analytics.searches_by_type?.image || 0}
                      </span>
                      <span className="admin__stat-card-label">Image Searches</span>
                    </div>
                  </div>

                  <div className="admin__stat-card">
                    <div className="admin__stat-card-icon admin__stat-card-icon--success">
                      <svg
                        width="24"
                        height="24"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="2"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                      >
                        <path d="M21 15V19A2 2 0 0 1 19 21H5A2 2 0 0 1 3 19V15" />
                        <polyline points="17 8 12 3 7 8" />
                        <line x1="12" y1="3" x2="12" y2="15" />
                      </svg>
                    </div>
                    <div className="admin__stat-card-info">
                      <span className="admin__stat-card-value">
                        {analytics.searches_by_type?.multimodal || 0}
                      </span>
                      <span className="admin__stat-card-label">Multimodal Searches</span>
                    </div>
                  </div>

                  <div className="admin__stat-card">
                    <div className="admin__stat-card-icon admin__stat-card-icon--warning">
                      <svg
                        width="24"
                        height="24"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="2"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                      >
                        <path d="M20.59 13.41l-7.17 7.17a2 2 0 0 1-2.83 0L2 12V2h10l8.59 8.59a2 2 0 0 1 0 2.82z" />
                        <line x1="7" y1="7" x2="7.01" y2="7" />
                      </svg>
                    </div>
                    <div className="admin__stat-card-info">
                      <span className="admin__stat-card-value">
                        {totalProducts || 0}
                      </span>
                      <span className="admin__stat-card-label">Total Products</span>
                    </div>
                  </div>
                </div>

                {/* Category Bar Chart */}
                {analytics.top_categories && analytics.top_categories.length > 0 && (
                  <div className="admin__chart-section">
                    <h3 className="admin__chart-title">Top Searched Categories</h3>
                    <div className="admin__bar-chart">
                      {analytics.top_categories.map((cat, index) => {
                        const maxCount = Math.max(
                          ...analytics.top_categories.map((c) => c.count || c.searches || 1)
                        )
                        const count = cat.count || cat.searches || 0
                        const percentage = (count / maxCount) * 100
                        return (
                          <div className="admin__bar-row" key={index}>
                            <span className="admin__bar-label">
                              {cat.category || cat.name || cat}
                            </span>
                            <div className="admin__bar-track">
                              <div
                                className="admin__bar-fill"
                                style={{ width: `${percentage}%` }}
                              />
                            </div>
                            <span className="admin__bar-value">{count}</span>
                          </div>
                        )
                      })}
                    </div>
                  </div>
                )}

                {/* Recent Searches */}
                {analytics.recent_searches && analytics.recent_searches.length > 0 && (
                  <div className="admin__chart-section">
                    <h3 className="admin__chart-title">Recent Searches</h3>
                    <div className="admin__recent-table-wrapper">
                      <table className="admin__table admin__table--compact">
                        <thead>
                          <tr>
                            <th>Type</th>
                            <th>Query</th>
                            <th>Results</th>
                            <th>Time</th>
                          </tr>
                        </thead>
                        <tbody>
                          {analytics.recent_searches.map((search, i) => (
                            <tr key={i}>
                              <td>
                                <span
                                  className={`badge ${
                                    search.search_type === 'image'
                                      ? 'badge-cyan'
                                      : 'badge-primary'
                                  }`}
                                >
                                  {search.search_type || 'image'}
                                </span>
                              </td>
                              <td className="admin__search-query-cell">
                                {search.query_text || '(image only)'}
                              </td>
                              <td>{search.result_count || '—'}</td>
                              <td className="admin__time-cell">
                                {search.timestamp
                                  ? new Date(search.timestamp).toLocaleString()
                                  : '—'}
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}
              </>
            ) : (
              <div className="admin__empty-analytics">
                <svg
                  width="48"
                  height="48"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="1.5"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                >
                  <line x1="18" y1="20" x2="18" y2="10" />
                  <line x1="12" y1="20" x2="12" y2="4" />
                  <line x1="6" y1="20" x2="6" y2="14" />
                </svg>
                <p>No analytics data yet. Start searching to generate data!</p>
              </div>
            )}
          </div>
        )}
      </div>

      {/* Toast Notification */}
      {toast && (
        <div className="toast-container">
          <div className={`toast toast-${toast.type}`}>
            {toast.type === 'success' ? (
              <svg
                width="20"
                height="20"
                viewBox="0 0 24 24"
                fill="none"
                stroke="var(--color-success)"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
              >
                <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" />
                <polyline points="22 4 12 14.01 9 11.01" />
              </svg>
            ) : (
              <svg
                width="20"
                height="20"
                viewBox="0 0 24 24"
                fill="none"
                stroke="var(--color-error)"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
              >
                <circle cx="12" cy="12" r="10" />
                <line x1="15" y1="9" x2="9" y2="15" />
                <line x1="9" y1="9" x2="15" y2="15" />
              </svg>
            )}
            <span>{toast.message}</span>
            <button
              className="btn btn-ghost btn-sm"
              onClick={() => setToast(null)}
              aria-label="Close notification"
              style={{ marginLeft: 'auto', padding: '4px' }}
            >
              ✕
            </button>
          </div>
        </div>
      )}
    </div>
  )
}

export default AdminDashboard
