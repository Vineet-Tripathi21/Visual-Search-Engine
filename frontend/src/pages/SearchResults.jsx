import { useState, useEffect, useMemo } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import ProductGrid from '../components/ProductGrid.jsx'
import FilterPanel from '../components/FilterPanel.jsx'
import LoadingSkeleton from '../components/LoadingSkeleton.jsx'
import SearchBar from '../components/SearchBar.jsx'
import ImageUpload from '../components/ImageUpload.jsx'
import useSearch from '../hooks/useSearch.js'
import { getCategories, getProducts } from '../api/client.js'
import './SearchResults.css'

function SearchResults() {
  const location = useLocation()
  const navigate = useNavigate()
  const { results, isLoading, error, searchByImage, searchMultimodal, searchMeta } = useSearch()

  const [sortBy, setSortBy] = useState('similarity')
  const [categories, setCategories] = useState([])
  const [activeFilters, setActiveFilters] = useState({})
  const [imagePreview, setImagePreview] = useState(null)
  const [currentFile, setCurrentFile] = useState(null)

  // Category browse state
  const [browseProducts, setBrowseProducts] = useState([])
  const [browseLoading, setBrowseLoading] = useState(false)
  const [browseCategory, setBrowseCategory] = useState(null)

  // Load categories
  useEffect(() => {
    getCategories()
      .then((data) => {
        const cats = Array.isArray(data) ? data : data.categories || []
        setCategories(cats.map((c) => (typeof c === 'string' ? c : c.name || c)))
      })
      .catch(() => setCategories([]))
  }, [])

  // Trigger search from navigation state
  useEffect(() => {
    const state = location.state
    if (state?.file) {
      setBrowseCategory(null)
      setBrowseProducts([])
      setCurrentFile(state.file)
      const reader = new FileReader()
      reader.onload = (e) => setImagePreview(e.target.result)
      reader.readAsDataURL(state.file)

      if (state.textQuery) {
        searchMultimodal(state.file, state.textQuery)
      } else {
        searchByImage(state.file)
      }
    } else if (state?.browseCategory) {
      // Category browse mode
      setBrowseCategory(state.browseCategory)
      setBrowseLoading(true)
      setCurrentFile(null)
      setImagePreview(null)
      getProducts({ category: state.browseCategory, limit: 100 })
        .then((data) => {
          const items = Array.isArray(data) ? data : data.products || data.items || []
          setBrowseProducts(items)
        })
        .catch(() => setBrowseProducts([]))
        .finally(() => setBrowseLoading(false))
    }
  }, [location.state])

  // New image upload on this page
  const handleNewImage = (file) => {
    setCurrentFile(file)
    const reader = new FileReader()
    reader.onload = (e) => setImagePreview(e.target.result)
    reader.readAsDataURL(file)
    searchByImage(file)
  }

  // Text search with current image
  const handleTextSearch = (query) => {
    if (currentFile) {
      searchMultimodal(currentFile, query)
    }
  }

  // Apply filters
  const handleApplyFilters = (filters) => {
    setActiveFilters(filters)
  }

  // Sorted and filtered results
  const displayResults = useMemo(() => {
    const source = browseCategory ? browseProducts : results
    let filtered = [...source]

    // Apply category filter
    if (activeFilters.categories?.length > 0) {
      filtered = filtered.filter((p) =>
        activeFilters.categories.includes(p.category)
      )
    }

    // Apply price filter
    if (activeFilters.minPrice != null) {
      filtered = filtered.filter((p) => (p.price || 0) >= activeFilters.minPrice)
    }
    if (activeFilters.maxPrice != null) {
      filtered = filtered.filter((p) => (p.price || 0) <= activeFilters.maxPrice)
    }

    // Sort
    switch (sortBy) {
      case 'price-asc':
        filtered.sort((a, b) => (a.price || 0) - (b.price || 0))
        break
      case 'price-desc':
        filtered.sort((a, b) => (b.price || 0) - (a.price || 0))
        break
      case 'similarity':
      default:
        break
    }

    return filtered
  }, [results, browseProducts, browseCategory, sortBy, activeFilters])

  const currentLoading = browseCategory ? browseLoading : isLoading
  const hasResults = displayResults.length > 0

  return (
    <div className="search-results">
      <div className="container">
        {/* Header */}
        <div className="search-results__header">
          <div className="search-results__header-left">
            <button className="btn btn-ghost btn-sm" onClick={() => navigate('/')}>
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <line x1="19" y1="12" x2="5" y2="12" />
                <polyline points="12 19 5 12 12 5" />
              </svg>
              Back
            </button>
            <h1 className="search-results__title">
              {browseCategory ? browseCategory : 'Search Results'}
            </h1>
          </div>

          {(hasResults || browseCategory) && (
            <div className="search-results__meta">
              <span className="search-results__count">
                {displayResults.length} product{displayResults.length !== 1 ? 's' : ''} found
              </span>
              <select
                className="input select search-results__sort"
                value={sortBy}
                onChange={(e) => setSortBy(e.target.value)}
                aria-label="Sort results"
              >
                {!browseCategory && <option value="similarity">Sort by Similarity</option>}
                <option value="price-asc">Price: Low → High</option>
                <option value="price-desc">Price: High → Low</option>
              </select>
            </div>
          )}
        </div>

        <div className="search-results__layout">
          {/* Sidebar */}
          <aside className="search-results__sidebar">
            {/* Image Preview */}
            {imagePreview ? (
              <div className="search-results__preview-card">
                <h4 className="search-results__preview-title">Search Image</h4>
                <div className="search-results__preview-image-wrapper">
                  <img src={imagePreview} alt="Search query" className="search-results__preview-image" />
                </div>
                <button
                  className="btn btn-secondary btn-sm search-results__change-btn"
                  onClick={() => {
                    setImagePreview(null)
                    setCurrentFile(null)
                  }}
                >
                  Change Image
                </button>
              </div>
            ) : (
              <div className="search-results__upload-inline">
                <ImageUpload onImageSelect={handleNewImage} compact />
              </div>
            )}

            {/* Text refinement */}
            {currentFile && (
              <div className="search-results__refine">
                <h4 className="search-results__refine-title">Refine with text</h4>
                <SearchBar
                  onSubmit={handleTextSearch}
                  placeholder="e.g. 'red color', 'under $50'..."
                />
              </div>
            )}

            {/* Filters */}
            {categories.length > 0 && (
              <FilterPanel
                categories={categories}
                onApply={handleApplyFilters}
                initialFilters={activeFilters}
              />
            )}
          </aside>

          {/* Main Content */}
          <div className="search-results__main">
            {currentLoading && (
              <LoadingSkeleton variant="card" count={8} />
            )}

            {error && !currentLoading && !browseCategory && (
              <div className="search-results__error">
                <div className="search-results__error-icon">⚠️</div>
                <h3 className="search-results__error-title">Something went wrong</h3>
                <p className="search-results__error-text">{error}</p>
                <button
                  className="btn btn-primary"
                  onClick={() => {
                    if (currentFile) searchByImage(currentFile)
                  }}
                >
                  Try Again
                </button>
              </div>
            )}

            {!currentLoading && !error && !hasResults && !location.state?.file && !browseCategory && (
              <div className="search-results__empty">
                <div className="search-results__empty-icon">🔍</div>
                <h3 className="search-results__empty-title">No search yet</h3>
                <p className="search-results__empty-text">
                  Upload an image to find visually similar products
                </p>
              </div>
            )}

            {!currentLoading && !error && !hasResults && (location.state?.file || browseCategory) && (
              <div className="search-results__empty">
                <div className="search-results__empty-icon">📭</div>
                <h3 className="search-results__empty-title">No products found</h3>
                <p className="search-results__empty-text">
                  {browseCategory
                    ? `No products in the "${browseCategory}" category yet`
                    : 'Try a different image or adjust your search criteria'}
                </p>
                <button className="btn btn-secondary" onClick={() => navigate('/')}>
                  Go Back
                </button>
              </div>
            )}

            {!currentLoading && !error && hasResults && (
              <ProductGrid products={displayResults} />
            )}
          </div>
        </div>
      </div>
    </div>
  )
}

export default SearchResults
