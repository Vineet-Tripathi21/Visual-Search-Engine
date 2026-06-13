import './LoadingSkeleton.css'

function LoadingSkeleton({ variant = 'card', count = 1 }) {
  const items = Array.from({ length: count }, (_, i) => i)

  if (variant === 'text') {
    return (
      <div className="skeleton-text-group" aria-busy="true" aria-label="Loading content">
        {items.map((i) => (
          <div key={i} className="skeleton-text-block">
            <div className="skeleton skeleton-text skeleton-text--title" />
            <div className="skeleton skeleton-text skeleton-text--body" />
            <div className="skeleton skeleton-text skeleton-text--body skeleton-text--short" />
          </div>
        ))}
      </div>
    )
  }

  if (variant === 'image') {
    return (
      <div className="skeleton-images" aria-busy="true" aria-label="Loading images">
        {items.map((i) => (
          <div key={i} className="skeleton skeleton-image" />
        ))}
      </div>
    )
  }

  if (variant === 'table-row') {
    return (
      <div className="skeleton-table" aria-busy="true" aria-label="Loading table">
        {items.map((i) => (
          <div key={i} className="skeleton-table-row">
            <div className="skeleton skeleton-table-cell skeleton-table-cell--img" />
            <div className="skeleton skeleton-table-cell skeleton-table-cell--text" />
            <div className="skeleton skeleton-table-cell skeleton-table-cell--text skeleton-table-cell--short" />
            <div className="skeleton skeleton-table-cell skeleton-table-cell--badge" />
            <div className="skeleton skeleton-table-cell skeleton-table-cell--price" />
          </div>
        ))}
      </div>
    )
  }

  if (variant === 'detail') {
    return (
      <div className="skeleton-detail" aria-busy="true" aria-label="Loading product details">
        <div className="skeleton skeleton-detail__image" />
        <div className="skeleton-detail__info">
          <div className="skeleton skeleton-text skeleton-text--badge" />
          <div className="skeleton skeleton-text skeleton-text--title skeleton-text--lg" />
          <div className="skeleton skeleton-text skeleton-text--body" />
          <div className="skeleton skeleton-text skeleton-text--body skeleton-text--short" />
          <div className="skeleton skeleton-text skeleton-text--price" />
          <div className="skeleton skeleton-text skeleton-text--body" />
          <div className="skeleton skeleton-text skeleton-text--body" />
          <div className="skeleton skeleton-text skeleton-text--body skeleton-text--short" />
        </div>
      </div>
    )
  }

  // Default: card variant
  return (
    <div className="skeleton-grid" aria-busy="true" aria-label="Loading products">
      {items.map((i) => (
        <div key={i} className="skeleton-card">
          <div className="skeleton skeleton-card__image" />
          <div className="skeleton-card__body">
            <div className="skeleton skeleton-text skeleton-text--badge" />
            <div className="skeleton skeleton-text skeleton-text--title" />
            <div className="skeleton skeleton-text skeleton-text--body" />
            <div className="skeleton-card__footer">
              <div className="skeleton skeleton-text skeleton-text--price" />
              <div className="skeleton skeleton-text skeleton-text--small" />
            </div>
          </div>
        </div>
      ))}
    </div>
  )
}

export default LoadingSkeleton
