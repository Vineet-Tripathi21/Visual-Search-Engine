import { useState, useRef, useCallback } from 'react'
import './ImageUpload.css'

function ImageUpload({ onImageSelect, compact = false }) {
  const [isDragging, setIsDragging] = useState(false)
  const [preview, setPreview] = useState(null)
  const [fileName, setFileName] = useState('')
  const fileInputRef = useRef(null)
  const dragCounter = useRef(0)

  const handleFile = useCallback((file) => {
    if (!file) return
    if (!file.type.startsWith('image/')) {
      alert('Please upload an image file (JPEG, PNG, or WebP)')
      return
    }
    if (file.size > 10 * 1024 * 1024) {
      alert('File size must be under 10MB')
      return
    }

    setFileName(file.name)
    const reader = new FileReader()
    reader.onload = (e) => {
      setPreview(e.target.result)
    }
    reader.readAsDataURL(file)

    if (onImageSelect) {
      onImageSelect(file)
    }
  }, [onImageSelect])

  const handleDragEnter = useCallback((e) => {
    e.preventDefault()
    e.stopPropagation()
    dragCounter.current += 1
    if (dragCounter.current === 1) {
      setIsDragging(true)
    }
  }, [])

  const handleDragLeave = useCallback((e) => {
    e.preventDefault()
    e.stopPropagation()
    dragCounter.current -= 1
    if (dragCounter.current === 0) {
      setIsDragging(false)
    }
  }, [])

  const handleDragOver = useCallback((e) => {
    e.preventDefault()
    e.stopPropagation()
  }, [])

  const handleDrop = useCallback((e) => {
    e.preventDefault()
    e.stopPropagation()
    setIsDragging(false)
    dragCounter.current = 0

    const file = e.dataTransfer.files?.[0]
    handleFile(file)
  }, [handleFile])

  const handleClick = () => {
    fileInputRef.current?.click()
  }

  const handleInputChange = (e) => {
    const file = e.target.files?.[0]
    handleFile(file)
  }

  const clearPreview = (e) => {
    e.stopPropagation()
    setPreview(null)
    setFileName('')
    if (fileInputRef.current) {
      fileInputRef.current.value = ''
    }
  }

  return (
    <div className={`upload ${compact ? 'upload--compact' : ''}`}>
      <div
        className={`upload__zone ${isDragging ? 'upload__zone--dragging' : ''} ${preview ? 'upload__zone--has-preview' : ''}`}
        onDragEnter={handleDragEnter}
        onDragLeave={handleDragLeave}
        onDragOver={handleDragOver}
        onDrop={handleDrop}
        onClick={handleClick}
        role="button"
        tabIndex={0}
        aria-label="Upload an image by dragging and dropping or clicking to browse"
        onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') handleClick() }}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept="image/jpeg,image/png,image/webp"
          onChange={handleInputChange}
          className="upload__input"
          aria-hidden="true"
          tabIndex={-1}
        />

        {preview ? (
          <div className="upload__preview">
            <img src={preview} alt="Upload preview" className="upload__preview-image" />
            <div className="upload__preview-overlay">
              <span className="upload__preview-name">{fileName}</span>
              <button
                className="upload__preview-clear btn btn-sm btn-secondary"
                onClick={clearPreview}
                aria-label="Remove uploaded image"
              >
                ✕ Remove
              </button>
            </div>
          </div>
        ) : (
          <div className="upload__content">
            <div className="upload__icon">
              <svg width="48" height="48" viewBox="0 0 48 48" fill="none" xmlns="http://www.w3.org/2000/svg">
                <rect x="6" y="10" width="36" height="28" rx="4" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
                <circle cx="18" cy="22" r="3" stroke="currentColor" strokeWidth="2" />
                <path d="M6 32L16 24L22 30L32 20L42 30" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
                <path d="M24 4V14M19 9L24 4L29 9" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
              </svg>
            </div>
            <div className="upload__text">
              <p className="upload__text-primary">
                Drag & drop an image or <span className="upload__text-highlight">click to browse</span>
              </p>
              <p className="upload__text-secondary">
                Supports JPEG, PNG, and WebP · Max 10MB
              </p>
            </div>
          </div>
        )}

        {/* Animated border */}
        <div className="upload__border" />
      </div>
    </div>
  )
}

export default ImageUpload
