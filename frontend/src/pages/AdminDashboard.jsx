import { useCallback, useEffect, useMemo, useState } from 'react'
import { motion } from 'framer-motion'
import { toast } from 'sonner'
import {
  Box,
  Layers,
  Loader2,
  Pencil,
  Plus,
  RefreshCw,
  Tag,
  Trash2,
  X,
} from 'lucide-react'
import {
  addProduct,
  deleteProduct,
  generateEmbeddings,
  getCategories,
  getProducts,
  getProductsCount,
} from '../api/client'
import { Dialog, DialogContent } from '../components/ui/dialog'
import { Button } from '../components/ui/button'

const EMPTY_FORM = {
  name: '',
  brand: '',
  category: '',
  price: '',
  description: '',
  image_url: '',
}

export default function AdminDashboard() {
  const [products, setProducts] = useState([])
  const [categories, setCategories] = useState([])
  const [totalProducts, setTotalProducts] = useState(0)
  const [loading, setLoading] = useState(true)
  const [showAddModal, setShowAddModal] = useState(false)
  const [formData, setFormData] = useState(EMPTY_FORM)
  const [imageFile, setImageFile] = useState(null)
  const [formSubmitting, setFormSubmitting] = useState(false)
  const [deleteConfirm, setDeleteConfirm] = useState(null)
  const [regenerating, setRegenerating] = useState(false)

  const fetchProducts = useCallback(async () => {
    setLoading(true)
    try {
      const data = await getProducts({ limit: 200 })
      const items = Array.isArray(data) ? data : data.products || data.items || []
      setProducts(items)
      
      const countData = await getProductsCount()
      setTotalProducts(countData?.count || 0)
    } catch {
      setProducts([])
      setTotalProducts(0)
      toast.error('Failed to load products')
    } finally {
      setLoading(false)
    }
  }, [])

  const fetchCategories = useCallback(async () => {
    try {
      const data = await getCategories()
      const cats = Array.isArray(data) ? data : data.categories || []
      setCategories(cats.map((c) => (typeof c === 'string' ? c : c.name || c)))
    } catch {
      setCategories([])
    }
  }, [])

  useEffect(() => {
    fetchProducts()
    fetchCategories()
  }, [fetchProducts, fetchCategories])

  const stats = useMemo(() => {
    const prices = products.map((p) => Number(p.price) || 0).filter(Boolean)
    const avg = prices.length ? prices.reduce((a, b) => a + b, 0) / prices.length : 0
    return {
      total: totalProducts,
      categories: categories.length,
      avgPrice: avg,
    }
  }, [products, categories, totalProducts])

  const handleAddProduct = async (e) => {
    e.preventDefault()
    if (!formData.name || !formData.price) {
      toast.error('Name and price are required')
      return
    }
    setFormSubmitting(true)
    try {
      const payload = new FormData()
      Object.entries(formData).forEach(([key, value]) => {
        if (value) payload.append(key, value)
      })
      if (imageFile) {
        payload.append('image', imageFile)
      }
      await addProduct(payload)
      toast.success('Product added successfully')
      setFormData(EMPTY_FORM)
      setImageFile(null)
      setShowAddModal(false)
      fetchProducts()
      fetchCategories()
    } catch {
      toast.error('Failed to add product')
    } finally {
      setFormSubmitting(false)
    }
  }

  const handleDelete = async (id) => {
    try {
      await deleteProduct(id)
      toast.success('Product deleted')
      setDeleteConfirm(null)
      fetchProducts()
    } catch {
      toast.error('Failed to delete product')
    }
  }

  const handleRegenerate = async () => {
    setRegenerating(true)
    try {
      const result = await generateEmbeddings()
      toast.success(
        `Search index rebuilt — ${result.total_indexed || result.processed || 'all'} products indexed`
      )
    } catch {
      toast.error('Failed to rebuild search index')
    } finally {
      setRegenerating(false)
    }
  }

  const statCards = [
    { icon: Box, label: 'Total products', value: stats.total },
    { icon: Layers, label: 'Categories', value: stats.categories },
    { icon: Tag, label: 'Avg. price', value: `$${Math.round(stats.avgPrice)}` },
  ]

  return (
    <div className="bg-aurora min-h-screen pb-16">
      <div className="mx-auto max-w-7xl px-5 pt-12 sm:px-8 sm:pt-16">
        <div className="mb-8 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
          <motion.div
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.45 }}
          >
            <h1 className="font-heading text-4xl font-semibold tracking-tight text-slate-900 sm:text-5xl">
              Product <span className="text-gradient">admin</span>
            </h1>
            <p className="mt-3 text-base text-slate-500">
              Manage the catalog that powers visual search.
            </p>
          </motion.div>

          <div className="flex flex-wrap items-center gap-2">
            <Button
              onClick={handleRegenerate}
              disabled={regenerating}
              className="h-11 gap-2 rounded-full border border-slate-200 bg-white px-5 text-slate-700 shadow-sm hover:bg-slate-50"
            >
              {regenerating ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <RefreshCw className="h-4 w-4" />
              )}
              Rebuild index
            </Button>
            <Button
              onClick={() => setShowAddModal(true)}
              className="h-11 gap-2 rounded-full bg-gradient-to-r from-indigo-500 to-violet-500 px-5 text-white shadow-lg shadow-indigo-500/25 hover:from-indigo-600 hover:to-violet-600"
            >
              <Plus className="h-4 w-4" />
              Add product
            </Button>
          </div>
        </div>

        <div className="mb-8 grid gap-4 sm:grid-cols-3">
          {statCards.map(({ icon: Icon, label, value }, i) => (
            <motion.div
              key={label}
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.35, delay: i * 0.06 }}
              className="flex items-center gap-4 rounded-2xl border border-slate-200/60 bg-white p-5 shadow-sm"
            >
              <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-indigo-50 text-indigo-600">
                <Icon className="h-5 w-5" />
              </div>
              <div>
                <p className="text-2xl font-semibold text-slate-900">{value}</p>
                <p className="text-sm text-slate-500">{label}</p>
              </div>
            </motion.div>
          ))}
        </div>

        <div className="overflow-hidden rounded-2xl border border-slate-200/60 bg-white shadow-sm">
          {loading ? (
            <div className="flex items-center justify-center gap-3 py-24 text-slate-500">
              <Loader2 className="h-5 w-5 animate-spin text-indigo-500" />
              Loading products…
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full min-w-[720px] text-left">
                <thead>
                  <tr className="border-b border-slate-100 bg-slate-50/80">
                    {['Product', 'Category', 'Price', 'Actions'].map((h) => (
                      <th
                        key={h}
                        className="px-5 py-3 text-xs font-semibold uppercase tracking-wider text-slate-400"
                      >
                        {h}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {products.length === 0 ? (
                    <tr>
                      <td colSpan={4} className="px-5 py-16 text-center text-slate-500">
                        No products found
                      </td>
                    </tr>
                  ) : (
                    products.map((product) => (
                      <tr key={product.id} className="border-b border-slate-100 last:border-0">
                        <td className="px-5 py-4">
                          <div className="flex items-center gap-4">
                            <img
                              src={product.image_url}
                              alt={product.name}
                              className="h-14 w-14 shrink-0 rounded-xl object-cover ring-1 ring-slate-200"
                              loading="lazy"
                            />
                            <div className="min-w-0 max-w-[200px] sm:max-w-[300px] md:max-w-[450px]">
                              <p className="truncate font-medium text-slate-900">{product.name}</p>
                              <p className="truncate text-sm text-slate-500">
                                {product.description || product.brand || '—'}
                              </p>
                            </div>
                          </div>
                        </td>
                        <td className="px-5 py-4 text-sm text-slate-600">
                          {product.category || '—'}
                        </td>
                        <td className="px-5 py-4 text-sm font-medium text-slate-900">
                          ${Number(product.price || 0).toFixed(2)}
                        </td>
                        <td className="px-5 py-4">
                          <div className="flex items-center gap-1">
                            <button
                              onClick={() => toast.info('Edit is not available yet')}
                              className="rounded-lg p-2 text-slate-400 transition-colors hover:bg-slate-100 hover:text-slate-700"
                              aria-label={`Edit ${product.name}`}
                            >
                              <Pencil className="h-4 w-4" />
                            </button>
                            {deleteConfirm === product.id ? (
                              <div className="flex items-center gap-1">
                                <button
                                  onClick={() => handleDelete(product.id)}
                                  className="rounded-lg bg-red-50 px-2 py-1 text-xs font-medium text-red-600"
                                >
                                  Confirm
                                </button>
                                <button
                                  onClick={() => setDeleteConfirm(null)}
                                  className="rounded-lg px-2 py-1 text-xs text-slate-500"
                                >
                                  Cancel
                                </button>
                              </div>
                            ) : (
                              <button
                                onClick={() => setDeleteConfirm(product.id)}
                                className="rounded-lg p-2 text-slate-400 transition-colors hover:bg-red-50 hover:text-red-600"
                                aria-label={`Delete ${product.name}`}
                              >
                                <Trash2 className="h-4 w-4" />
                              </button>
                            )}
                          </div>
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>

      <Dialog open={showAddModal} onOpenChange={setShowAddModal}>
        <DialogContent className="max-w-lg border-slate-200/70 bg-white p-0">
          <div className="flex items-center justify-between border-b border-slate-100 px-6 py-4">
            <h2 className="font-heading text-lg font-semibold text-slate-900">Add product</h2>
            <button
              onClick={() => setShowAddModal(false)}
              className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
          <form onSubmit={handleAddProduct} className="space-y-4 px-6 py-5">
            {[
              { id: 'name', label: 'Product name', required: true },
              { id: 'brand', label: 'Brand' },
              { id: 'price', label: 'Price (USD)', type: 'number', required: true },
              { id: 'image_url', label: 'Image URL' },
            ].map(({ id, label, type = 'text', required }) => (
              <div key={id}>
                <label htmlFor={id} className="mb-1.5 block text-sm font-medium text-slate-700">
                  {label}
                </label>
                <input
                  id={id}
                  name={id}
                  type={type}
                  required={required}
                  value={formData[id]}
                  onChange={(e) => setFormData((prev) => ({ ...prev, [id]: e.target.value }))}
                  className="w-full rounded-xl border border-slate-200 px-3 py-2.5 text-sm text-slate-900 outline-none transition focus:border-indigo-400 focus:ring-2 focus:ring-indigo-100"
                />
              </div>
            ))}
            <div>
              <label htmlFor="imageFile" className="mb-1.5 block text-sm font-medium text-slate-700">
                Or Upload Image File
              </label>
              <input
                id="imageFile"
                name="imageFile"
                type="file"
                accept="image/*"
                onChange={(e) => setImageFile(e.target.files[0])}
                className="w-full text-sm text-slate-500 file:mr-4 file:py-2 file:px-4 file:rounded-full file:border-0 file:text-sm file:font-semibold file:bg-indigo-50 file:text-indigo-700 hover:file:bg-indigo-100"
              />
            </div>
            <div>
              <label htmlFor="category" className="mb-1.5 block text-sm font-medium text-slate-700">
                Category
              </label>
              <select
                id="category"
                name="category"
                value={formData.category}
                onChange={(e) => setFormData((prev) => ({ ...prev, category: e.target.value }))}
                className="w-full rounded-xl border border-slate-200 px-3 py-2.5 text-sm text-slate-900 outline-none transition focus:border-indigo-400 focus:ring-2 focus:ring-indigo-100"
              >
                <option value="">Select category</option>
                {categories.map((cat) => (
                  <option key={cat} value={cat}>
                    {cat}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label htmlFor="description" className="mb-1.5 block text-sm font-medium text-slate-700">
                Description
              </label>
              <textarea
                id="description"
                name="description"
                rows={3}
                value={formData.description}
                onChange={(e) => setFormData((prev) => ({ ...prev, description: e.target.value }))}
                className="w-full rounded-xl border border-slate-200 px-3 py-2.5 text-sm text-slate-900 outline-none transition focus:border-indigo-400 focus:ring-2 focus:ring-indigo-100"
              />
            </div>
            <Button
              type="submit"
              disabled={formSubmitting}
              className="h-11 w-full rounded-full bg-gradient-to-r from-indigo-500 to-violet-500 text-white shadow-lg shadow-indigo-500/25 hover:from-indigo-600 hover:to-violet-600"
            >
              {formSubmitting ? <Loader2 className="h-4 w-4 animate-spin" /> : 'Save product'}
            </Button>
          </form>
        </DialogContent>
      </Dialog>
    </div>
  )
}
