import { useNavigate } from 'react-router-dom'
import './ProductCard.css'

function ProductCard({ product, similarity }) {
  const navigate = useNavigate()

  const handleClick = () => {
    navigate(`/product/${product.id || product._id}`, {
      state: { product, similarity },
    })
  }

  const similarityPercent = similarity != null ? Math.round(similarity) : null

  const getSimilarityColor = () => {
    if (similarityPercent >= 90) return 'similarity--high'
    if (similarityPercent >= 70) return 'similarity--medium'
    return 'similarity--low'
  }

  const formatPrice = (price) => {
    if (price == null) return null
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'USD',
    }).format(price)
  }

  const imageUrl = product.image_url || product.imageUrl || product.image || ''
  const name = product.name || product.title || 'Untitled Product'
  const brand = product.brand || ''
  const category = product.category || ''
  const price = product.price

  return (
    <article className="product-card" onClick={handleClick} role="button" tabIndex={0}
      onKeyDown={(e) => { if (e.key === 'Enter') handleClick() }}
      aria-label={`View details for ${name}`}
    >
      <div className="product-card__image-container">
        <img
          src={imageUrl}
          alt={name}
          className="product-card__image"
          loading="lazy"
          onError={(e) => {
            e.target.src = 'data:image/svg+xml,' + encodeURIComponent(
              '<svg xmlns="http://www.w3.org/2000/svg" width="200" height="200" viewBox="0 0 200 200"><rect fill="#1a1a2e" width="200" height="200"/><text x="100" y="100" fill="#475569" font-family="sans-serif" font-size="14" text-anchor="middle" dy=".3em">No Image</text></svg>'
            )
          }}
        />
        {similarityPercent != null && (
          <span className={`product-card__similarity ${getSimilarityColor()}`}>
            {similarityPercent}% match
          </span>
        )}
      </div>

      <div className="product-card__body">
        {category && (
          <span className="product-card__category badge badge-cyan">{category}</span>
        )}
        <h3 className="product-card__name">{name}</h3>
        {brand && <p className="product-card__brand">{brand}</p>}
        <div className="product-card__footer">
          {price != null && (
            <span className="product-card__price">{formatPrice(price)}</span>
          )}
          <span className="product-card__action">
            View Details →
          </span>
        </div>
      </div>

      <div className="product-card__glow" aria-hidden="true" />
    </article>
  )
}

export default ProductCard
