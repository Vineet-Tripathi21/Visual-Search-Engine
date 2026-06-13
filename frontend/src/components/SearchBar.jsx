import { useState } from 'react'
import './SearchBar.css'

function SearchBar({ onSubmit, placeholder, initialValue = '', disabled = false }) {
  const [query, setQuery] = useState(initialValue)

  const handleSubmit = (e) => {
    e.preventDefault()
    if (query.trim() && onSubmit) {
      onSubmit(query.trim())
    }
  }

  return (
    <form className="searchbar" onSubmit={handleSubmit} role="search" aria-label="Text search">
      <div className="searchbar__wrapper">
        <div className="searchbar__icon" aria-hidden="true">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <circle cx="11" cy="11" r="8" />
            <line x1="21" y1="21" x2="16.65" y2="16.65" />
          </svg>
        </div>

        <input
          type="text"
          className="searchbar__input"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder={placeholder || "Describe what you're looking for..."}
          disabled={disabled}
          aria-label="Search query"
        />

        <button
          type="submit"
          className="searchbar__submit btn btn-primary"
          disabled={disabled || !query.trim()}
          aria-label="Search"
        >
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
            <line x1="5" y1="12" x2="19" y2="12" />
            <polyline points="12 5 19 12 12 19" />
          </svg>
          <span className="searchbar__submit-text">Search</span>
        </button>
      </div>
    </form>
  )
}

export default SearchBar
