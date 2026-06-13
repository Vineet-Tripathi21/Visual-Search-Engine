import ProductCard from './ProductCard.jsx'
import './ProductGrid.css'

function ProductGrid({ products = [] }) {
  if (!products.length) return null

  return (
    <div className="product-grid stagger-children" role="list" aria-label="Product results">
      {products.map((product, index) => (
        <div className="product-grid__item" role="listitem" key={product.id || product._id || index}>
          <ProductCard
            product={product}
            similarity={product.similarity_score ?? product.similarity ?? product.score}
          />
        </div>
      ))}
    </div>
  )
}

export default ProductGrid
