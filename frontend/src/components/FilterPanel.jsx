import { useState, useEffect } from 'react'
import './FilterPanel.css'

function FilterPanel({ categories = [], onApply, initialFilters = {} }) {
  const [selectedCategories, setSelectedCategories] = useState(initialFilters.categories || [])
  const [minPrice, setMinPrice] = useState(initialFilters.minPrice || '')
  const [maxPrice, setMaxPrice] = useState(initialFilters.maxPrice || '')
  const [isCollapsed, setIsCollapsed] = useState(false)

  useEffect(() => {
    const mq = window.matchMedia('(max-width: 768px)')
    setIsCollapsed(mq.matches)
    const handler = (e) => setIsCollapsed(e.matches)
    mq.addEventListener('change', handler)
    return () => mq.removeEventListener('change', handler)
  }, [])

  const handleCategoryToggle = (cat) => {
    setSelectedCategories((prev) =>
      prev.includes(cat) ? prev.filter((c) => c !== cat) : [...prev, cat]
    )
  }

  const handleApply = () => {
    if (onApply) {
      onApply({
        categories: selectedCategories,
        minPrice: minPrice ? Number(minPrice) : undefined,
        maxPrice: maxPrice ? Number(maxPrice) : undefined,
      })
    }
  }

  const handleClear = () => {
    setSelectedCategories([])
    setMinPrice('')
    setMaxPrice('')
    if (onApply) {
      onApply({ categories: [], minPrice: undefined, maxPrice: undefined })
    }
  }

  const hasActiveFilters = selectedCategories.length > 0 || minPrice || maxPrice

  return (
    <aside className="filter-panel" aria-label="Search filters">
      <button
        className="filter-panel__toggle"
        onClick={() => setIsCollapsed(!isCollapsed)}
        aria-expanded={!isCollapsed}
      >
        <span className="filter-panel__toggle-icon">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <line x1="4" y1="6" x2="20" y2="6" />
            <line x1="8" y1="12" x2="20" y2="12" />
            <line x1="12" y1="18" x2="20" y2="18" />
          </svg>
        </span>
        <span>Filters</span>
        {hasActiveFilters && <span className="filter-panel__badge">{selectedCategories.length + (minPrice ? 1 : 0) + (maxPrice ? 1 : 0)}</span>}
        <span className={`filter-panel__chevron ${isCollapsed ? '' : 'filter-panel__chevron--open'}`}>
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <polyline points="6 9 12 15 18 9" />
          </svg>
        </span>
      </button>

      <div className={`filter-panel__content ${isCollapsed ? 'filter-panel__content--collapsed' : ''}`}>
        {categories.length > 0 && (
          <div className="filter-panel__section">
            <h4 className="filter-panel__section-title">Categories</h4>
            <div className="filter-panel__categories">
              {categories.map((cat) => (
                <label key={cat} className="filter-panel__checkbox-label">
                  <input
                    type="checkbox"
                    className="filter-panel__checkbox"
                    checked={selectedCategories.includes(cat)}
                    onChange={() => handleCategoryToggle(cat)}
                  />
                  <span className="filter-panel__checkbox-custom" />
                  <span className="filter-panel__checkbox-text">{cat}</span>
                </label>
              ))}
            </div>
          </div>
        )}

        <div className="filter-panel__section">
          <h4 className="filter-panel__section-title">Price Range</h4>
          <div className="filter-panel__price-inputs">
            <input
              type="number"
              className="input filter-panel__price-input"
              placeholder="Min"
              value={minPrice}
              onChange={(e) => setMinPrice(e.target.value)}
              min="0"
              aria-label="Minimum price"
            />
            <span className="filter-panel__price-separator">—</span>
            <input
              type="number"
              className="input filter-panel__price-input"
              placeholder="Max"
              value={maxPrice}
              onChange={(e) => setMaxPrice(e.target.value)}
              min="0"
              aria-label="Maximum price"
            />
          </div>
        </div>

        <div className="filter-panel__actions">
          <button className="btn btn-primary btn-sm" onClick={handleApply}>
            Apply Filters
          </button>
          {hasActiveFilters && (
            <button className="btn btn-ghost btn-sm" onClick={handleClear}>
              Clear All
            </button>
          )}
        </div>
      </div>
    </aside>
  )
}

export default FilterPanel
