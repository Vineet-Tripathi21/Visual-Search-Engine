import { useRef, useState, useEffect } from 'react'
import ProductCard from './ProductCard.jsx'
import './SimilarCarousel.css'

function SimilarCarousel({ products = [], title = 'Similar Products' }) {
  const scrollRef = useRef(null)
  const [canScrollLeft, setCanScrollLeft] = useState(false)
  const [canScrollRight, setCanScrollRight] = useState(false)

  const checkScroll = () => {
    const el = scrollRef.current
    if (!el) return
    setCanScrollLeft(el.scrollLeft > 10)
    setCanScrollRight(el.scrollLeft < el.scrollWidth - el.clientWidth - 10)
  }

  useEffect(() => {
    checkScroll()
    const el = scrollRef.current
    if (el) {
      el.addEventListener('scroll', checkScroll, { passive: true })
      window.addEventListener('resize', checkScroll)
    }
    return () => {
      if (el) el.removeEventListener('scroll', checkScroll)
      window.removeEventListener('resize', checkScroll)
    }
  }, [products])

  const scroll = (direction) => {
    const el = scrollRef.current
    if (!el) return
    const cardWidth = 300
    const scrollAmount = direction === 'left' ? -cardWidth : cardWidth
    el.scrollBy({ left: scrollAmount, behavior: 'smooth' })
  }

  if (!products.length) return null

  return (
    <section className="carousel" aria-label={title}>
      <div className="carousel__header">
        <h3 className="carousel__title">{title}</h3>
        <div className="carousel__controls">
          <button
            className="carousel__arrow carousel__arrow--left"
            onClick={() => scroll('left')}
            disabled={!canScrollLeft}
            aria-label="Scroll left"
          >
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <polyline points="15 18 9 12 15 6" />
            </svg>
          </button>
          <button
            className="carousel__arrow carousel__arrow--right"
            onClick={() => scroll('right')}
            disabled={!canScrollRight}
            aria-label="Scroll right"
          >
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <polyline points="9 18 15 12 9 6" />
            </svg>
          </button>
        </div>
      </div>

      <div className="carousel__track" ref={scrollRef}>
        {products.map((product, index) => (
          <div className="carousel__slide" key={product.id || product._id || index}>
            <ProductCard
              product={product}
              similarity={product.similarity_score ?? product.similarity ?? product.score}
            />
          </div>
        ))}
      </div>

      {/* Fade edges */}
      {canScrollLeft && <div className="carousel__fade carousel__fade--left" aria-hidden="true" />}
      {canScrollRight && <div className="carousel__fade carousel__fade--right" aria-hidden="true" />}
    </section>
  )
}

export default SimilarCarousel
