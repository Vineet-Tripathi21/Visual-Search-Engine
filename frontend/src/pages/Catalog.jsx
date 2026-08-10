import { useEffect, useMemo, useState } from 'react'
import { motion } from 'framer-motion'
import { ProductCard } from '../components/ProductCard'
import { SkeletonCard } from '../components/SkeletonCard'
import { QuickViewModal } from '../components/QuickViewModal'
import { getCategories, getProducts } from '../api/client'

export default function Catalog() {
  const [products, setProducts] = useState([])
  const [categories, setCategories] = useState([])
  const [activeCategory, setActiveCategory] = useState('All')
  const [loading, setLoading] = useState(true)
  const [quickView, setQuickView] = useState(null)

  useEffect(() => {
    getCategories()
      .then((data) => {
        const cats = Array.isArray(data) ? data : data.categories || []
        setCategories(cats.map((c) => (typeof c === 'string' ? c : c.name || c)))
      })
      .catch(() => setCategories([]))
  }, [])

  useEffect(() => {
    setLoading(true)
    const params = { limit: 100 }
    if (activeCategory !== 'All') params.category = activeCategory

    getProducts(params)
      .then((data) => {
        const items = Array.isArray(data) ? data : data.products || data.items || []
        setProducts(items)
      })
      .catch(() => setProducts([]))
      .finally(() => setLoading(false))
  }, [activeCategory])

  const filterOptions = useMemo(() => ['All', ...categories], [categories])

  return (
    <div className="bg-aurora min-h-screen pb-16">
      <div className="mx-auto max-w-7xl px-5 pt-12 sm:px-8 sm:pt-16">
        <motion.div
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.45 }}
          className="mb-8 text-center"
        >
          <h1 className="font-heading text-4xl font-semibold tracking-tight text-slate-900 sm:text-5xl">
            Browse the <span className="text-gradient">catalog</span>
          </h1>
          <p className="mx-auto mt-4 max-w-xl text-base text-slate-500 sm:text-lg">
            Explore every product available for visual matching.
          </p>
        </motion.div>

        <div className="mb-10 flex flex-wrap items-center justify-center gap-2">
          {filterOptions.map((cat) => {
            const active = activeCategory === cat
            return (
              <button
                key={cat}
                onClick={() => setActiveCategory(cat)}
                className={`rounded-full px-4 py-2 text-sm font-medium transition-colors ${
                  active
                    ? 'bg-indigo-500 text-white shadow-sm shadow-indigo-500/25'
                    : 'border border-slate-200 bg-white text-slate-600 hover:border-slate-300 hover:text-slate-900'
                }`}
              >
                {cat}
              </button>
            )
          })}
        </div>

        <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 lg:gap-8">
          {loading
            ? Array.from({ length: 8 }).map((_, i) => <SkeletonCard key={i} />)
            : products.map((product, i) => (
                <ProductCard
                  key={product.id}
                  product={product}
                  index={i}
                  onQuickView={setQuickView}
                />
              ))}
        </div>

        {!loading && products.length === 0 && (
          <p className="py-20 text-center text-slate-500">No products in this category yet.</p>
        )}
      </div>

      <QuickViewModal
        open={!!quickView}
        onClose={() => setQuickView(null)}
        product={quickView}
      />
    </div>
  )
}
