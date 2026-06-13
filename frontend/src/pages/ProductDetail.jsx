import { useState, useEffect } from 'react'
import { useParams, useNavigate, useLocation } from 'react-router-dom'
import SimilarCarousel from '../components/SimilarCarousel.jsx'
import LoadingSkeleton from '../components/LoadingSkeleton.jsx'
import { getProduct, getSimilarProducts } from '../api/client.js'
import './ProductDetail.css'

function ProductDetail() {
  const { id } = useParams()
  const navigate = useNavigate()
  const location = useLocation()

  const [product, setProduct] = useState(location.state?.product || null)
  const [similarProducts, setSimilarProducts] = useState([])
  const [isLoading, setIsLoading] = useState(!location.state?.product)
  const [error, setError] = useState(null)
  const similarity = location.state?.similarity

  useEffect(() => {
    window.scrollTo(0, 0)

    if (!product) {
      setIsLoading(true)
      getProduct(id)
        .then((data) => {
          setProduct(data)
          setIsLoading(false)
        })
        .catch((err) => {
          setError(err.message || 'Failed to load product')
          setIsLoading(false)
        })
    }

    getSimilarProducts(id, 8)
      .then((data) => {
        const raw = Array.isArray(data) ? data : data.results || data.products || []
        // Flatten SearchResult[] → flat product objects with similarity_score
        const items = raw.map((item) =>
          item.product
            ? { ...item.product, similarity_score: item.similarity_score }
            : item
        )
        setSimilarProducts(items)
      })
      .catch(() => setSimilarProducts([]))
  }, [id])

  const formatPrice = (price) => {
    if (price == null) return null
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'USD',
    }).format(price)
  }

  if (isLoading) {
    return (
      <div className="product-detail container">
        <LoadingSkeleton variant="detail" />
      </div>
    )
  }

  if (error || !product) {
    return (
      <div className="product-detail container">
        <div className="product-detail__error">
          <div className="product-detail__error-icon">😔</div>
          <h2>Product not found</h2>
          <p>{error || 'The product you are looking for does not exist.'}</p>
          <button className="btn btn-primary" onClick={() => navigate('/')}>
            Go Home
          </button>
        </div>
      </div>
    )
  }

  const imageUrl = product.image_url || product.imageUrl || product.image || ''
  const name = product.name || product.title || 'Untitled Product'
  const brand = product.brand || ''
  const category = product.category || ''
  const price = product.price
  const description = product.description || ''
  const similarityPercent = similarity != null ? Math.round(similarity) : null

  return (
    <div className="product-detail">
      <div className="container">
        {/* Breadcrumb */}
        <nav className="product-detail__breadcrumb" aria-label="Breadcrumb">
          <button className="product-detail__breadcrumb-link" onClick={() => navigate('/')}>
            Home
          </button>
          <span className="product-detail__breadcrumb-sep">/</span>
          <button className="product-detail__breadcrumb-link" onClick={() => navigate(-1)}>
            Search Results
          </button>
          <span className="product-detail__breadcrumb-sep">/</span>
          <span className="product-detail__breadcrumb-current">{name}</span>
        </nav>

        {/* Product Content */}
        <div className="product-detail__content">
          {/* Image Section */}
          <div className="product-detail__image-section">
            <div className="product-detail__image-wrapper">
              <img
                src={imageUrl}
                alt={name}
                className="product-detail__image"
                onError={(e) => {
                  e.target.src = 'data:image/svg+xml,' + encodeURIComponent(
                    '<svg xmlns="http://www.w3.org/2000/svg" width="400" height="400" viewBox="0 0 400 400"><rect fill="#1a1a2e" width="400" height="400"/><text x="200" y="200" fill="#475569" font-family="sans-serif" font-size="18" text-anchor="middle" dy=".3em">No Image Available</text></svg>'
                  )
                }}
              />
              {similarityPercent != null && (
                <div className="product-detail__similarity-badge">
                  <span className="product-detail__similarity-value">{similarityPercent}%</span>
                  <span className="product-detail__similarity-label">match</span>
                </div>
              )}
            </div>
          </div>

          {/* Info Section */}
          <div className="product-detail__info">
            {category && (
              <span className="badge badge-cyan product-detail__category">{category}</span>
            )}

            <h1 className="product-detail__name">{name}</h1>

            {brand && (
              <p className="product-detail__brand">
                by <span className="product-detail__brand-name">{brand}</span>
              </p>
            )}

            {price != null && (
              <div className="product-detail__price-section">
                <span className="product-detail__price">{formatPrice(price)}</span>
              </div>
            )}

            {similarityPercent != null && (
              <div className="product-detail__similarity-info">
                <div className="product-detail__similarity-bar-wrapper">
                  <div
                    className="product-detail__similarity-bar"
                    style={{ width: `${similarityPercent}%` }}
                  />
                </div>
                <span className="product-detail__similarity-text">
                  {similarityPercent}% visual similarity match
                </span>
              </div>
            )}

            {description && (
              <div className="product-detail__description-section">
                <h3 className="product-detail__section-title">Description</h3>
                <p className="product-detail__description">{description}</p>
              </div>
            )}

            {/* Product metadata */}
            <div className="product-detail__meta">
              {product.id && (
                <div className="product-detail__meta-item">
                  <span className="product-detail__meta-label">Product ID</span>
                  <span className="product-detail__meta-value">{product.id || product._id}</span>
                </div>
              )}
              {category && (
                <div className="product-detail__meta-item">
                  <span className="product-detail__meta-label">Category</span>
                  <span className="product-detail__meta-value">{category}</span>
                </div>
              )}
              {brand && (
                <div className="product-detail__meta-item">
                  <span className="product-detail__meta-label">Brand</span>
                  <span className="product-detail__meta-value">{brand}</span>
                </div>
              )}
            </div>

            <div className="product-detail__actions">
              <button className="btn btn-primary btn-lg" onClick={() => navigate(-1)}>
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                  <line x1="19" y1="12" x2="5" y2="12" />
                  <polyline points="12 19 5 12 12 5" />
                </svg>
                Back to Results
              </button>
            </div>
          </div>
        </div>

        {/* Similar Products */}
        {similarProducts.length > 0 && (
          <section className="product-detail__similar">
            <SimilarCarousel products={similarProducts} title="Visually Similar Products" />
          </section>
        )}
      </div>
    </div>
  )
}

export default ProductDetail
