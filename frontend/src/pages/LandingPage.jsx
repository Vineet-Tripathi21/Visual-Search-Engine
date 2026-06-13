import { useState, useEffect, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import ImageUpload from '../components/ImageUpload.jsx'
import SearchBar from '../components/SearchBar.jsx'
import { getCategories } from '../api/client.js'
import './LandingPage.css'

function LandingPage() {
  const navigate = useNavigate()
  const [selectedFile, setSelectedFile] = useState(null)
  const [textQuery, setTextQuery] = useState('')
  const [categories, setCategories] = useState([])

  useEffect(() => {
    getCategories()
      .then((data) => {
        const cats = Array.isArray(data) ? data : data.categories || []
        setCategories(cats.slice(0, 8))
      })
      .catch(() => {
        setCategories(['Electronics', 'Clothing', 'Shoes', 'Furniture', 'Accessories', 'Sports'])
      })
  }, [])

  const handleImageSelect = useCallback((file) => {
    setSelectedFile(file)
    navigate('/search', { state: { file, textQuery } })
  }, [navigate, textQuery])

  const handleTextSearch = useCallback((query) => {
    setTextQuery(query)
    if (query.trim()) {
      navigate('/search', { state: { textQuery: query } })
    }
  }, [navigate])

  const steps = [
    {
      icon: (
        <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
          <rect x="3" y="3" width="18" height="18" rx="3" />
          <circle cx="8.5" cy="8.5" r="1.5" />
          <path d="M21 15L16 10L5 21" />
        </svg>
      ),
      title: 'Upload Image',
      description: 'Drag and drop or browse to upload a product image you want to find.',
    },
    {
      icon: (
        <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
          <path d="M12 2a4 4 0 0 0-4 4v2H6a2 2 0 0 0-2 2v10a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V10a2 2 0 0 0-2-2h-2V6a4 4 0 0 0-4-4Z" />
          <circle cx="12" cy="15" r="2" />
          <path d="M12 17v2" />
        </svg>
      ),
      title: 'Smart Analysis',
      description: 'The system extracts visual features and matches them against our product catalog.',
    },
    {
      icon: (
        <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
          <path d="M9 3H5a2 2 0 0 0-2 2v4" />
          <path d="M15 3h4a2 2 0 0 1 2 2v4" />
          <path d="M9 21H5a2 2 0 0 1-2-2v-4" />
          <path d="M15 21h4a2 2 0 0 0 2-2v-4" />
          <line x1="12" y1="8" x2="12" y2="16" />
          <line x1="8" y1="12" x2="16" y2="12" />
        </svg>
      ),
      title: 'Discover Results',
      description: 'Browse visually similar products ranked by similarity score instantly.',
    },
  ]

  const categoryIcons = ['📱', '👕', '👟', '🪑', '⌚', '⚽', '📷', '🎧']

  return (
    <div className="landing">
      {/* Animated Background */}
      <div className="landing__bg" aria-hidden="true">
        <div className="landing__bg-orb landing__bg-orb--1" />
        <div className="landing__bg-orb landing__bg-orb--2" />
        <div className="landing__bg-orb landing__bg-orb--3" />
      </div>

      {/* Hero Section */}
      <section className="landing__hero">
        <div className="container">
          <div className="landing__hero-content">
            <div className="landing__hero-badge badge badge-primary">
              ✨ Visual Product Search
            </div>
            <h1 className="landing__hero-title">
              Find Products <br />
              <span className="gradient-text">by Image</span>
            </h1>
            <p className="landing__hero-subtitle">
              Upload any product image and discover visually similar items instantly.
              Smart image matching finds what you need in seconds.
            </p>

            <div className="landing__hero-upload">
              <ImageUpload onImageSelect={handleImageSelect} />
            </div>

            <div className="landing__hero-divider">
              <span className="landing__hero-divider-line" />
              <span className="landing__hero-divider-text">or describe what you need</span>
              <span className="landing__hero-divider-line" />
            </div>

            <div className="landing__hero-search">
              <SearchBar
                onSubmit={handleTextSearch}
                placeholder="Describe what you're looking for..."
              />
            </div>


          </div>
        </div>
      </section>

      {/* How It Works */}
      <section className="landing__how" id="how-it-works">
        <div className="container">
          <div className="landing__section-header">
            <span className="badge badge-cyan">How It Works</span>
            <h2 className="landing__section-title">
              Three Simple Steps to <span className="gradient-text">Find Anything</span>
            </h2>
            <p className="landing__section-subtitle">
              Our smart pipeline makes product discovery effortless
            </p>
          </div>

          <div className="landing__steps">
            {steps.map((step, index) => (
              <div className="landing__step" key={index}>
                <div className="landing__step-number">{String(index + 1).padStart(2, '0')}</div>
                <div className="landing__step-icon">{step.icon}</div>
                <h3 className="landing__step-title">{step.title}</h3>
                <p className="landing__step-description">{step.description}</p>
                {index < steps.length - 1 && (
                  <div className="landing__step-connector" aria-hidden="true">
                    <svg width="40" height="12" viewBox="0 0 40 12" fill="none">
                      <path d="M0 6H32M32 6L26 1M32 6L26 11" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
                    </svg>
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Categories */}
      {categories.length > 0 && (
        <section className="landing__categories">
          <div className="container">
            <div className="landing__section-header">
              <span className="badge badge-primary">Browse</span>
              <h2 className="landing__section-title">
                Explore <span className="gradient-text">Categories</span>
              </h2>
              <p className="landing__section-subtitle">
                Discover products across various categories
              </p>
            </div>

            <div className="landing__category-grid stagger-children">
              {categories.map((cat, index) => (
                <button
                  key={cat}
                  className="landing__category-card"
                  onClick={() => navigate('/search', { state: { browseCategory: typeof cat === 'string' ? cat : cat.name || '' } })}
                  aria-label={`Browse ${typeof cat === 'string' ? cat : cat.name || 'category'}`}
                >
                  <span className="landing__category-icon">
                    {categoryIcons[index % categoryIcons.length]}
                  </span>
                  <span className="landing__category-name">
                    {typeof cat === 'string' ? cat : cat.name || cat}
                  </span>
                </button>
              ))}
            </div>
          </div>
        </section>
      )}

      {/* Footer */}
      <footer className="landing__footer">
        <div className="container">
          <p className="landing__footer-text">
            Built with ❤️ · Visual Product Search Engine
          </p>
        </div>
      </footer>
    </div>
  )
}

export default LandingPage
