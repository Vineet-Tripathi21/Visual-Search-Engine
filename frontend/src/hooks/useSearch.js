import { useState, useCallback } from 'react'
import {
  searchByImage as apiSearchByImage,
  searchMultimodal as apiSearchMultimodal,
  searchByText as apiSearchByText,
} from '../api/client.js'

/**
 * Normalises the API response into a flat array of product objects,
 * each with a `similarity_score` field attached directly.
 *
 * The backend returns: { results: [{ product: {...}, similarity_score: 85.3 }, ...] }
 * We flatten it to:    [{ id, name, ..., similarity_score: 85.3 }, ...]
 */
function normaliseResults(data) {
  const raw = data?.results || data?.products || data || []
  if (!Array.isArray(raw)) return []

  return raw.map((item) => {
    // If the item has a nested `product` key (SearchResult schema)
    if (item.product) {
      return {
        ...item.product,
        similarity_score: item.similarity_score ?? item.score ?? null,
      }
    }
    // Already a flat product object
    return item
  })
}

function useSearch() {
  const [results, setResults] = useState([])
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState(null)
  const [searchMeta, setSearchMeta] = useState(null)

  const handleSearchByImage = useCallback(async (file) => {
    setIsLoading(true)
    setError(null)
    setResults([])
    setSearchMeta(null)

    try {
      const data = await apiSearchByImage(file)
      const products = normaliseResults(data)
      setResults(products)
      setSearchMeta({
        totalResults: products.length,
        searchType: 'image',
        searchId: data?.search_id,
        timestamp: Date.now(),
      })
    } catch (err) {
      setError(err.message || 'Failed to search. Please try again.')
      setResults([])
    } finally {
      setIsLoading(false)
    }
  }, [])

  const handleSearchMultimodal = useCallback(async (file, text) => {
    setIsLoading(true)
    setError(null)
    setResults([])
    setSearchMeta(null)

    try {
      const data = await apiSearchMultimodal(file, text)
      const products = normaliseResults(data)
      setResults(products)
      setSearchMeta({
        totalResults: products.length,
        searchType: 'multimodal',
        query: text,
        searchId: data?.search_id,
        timestamp: Date.now(),
      })
    } catch (err) {
      setError(err.message || 'Failed to search. Please try again.')
      setResults([])
    } finally {
      setIsLoading(false)
    }
  }, [])

  const handleSearchByText = useCallback(async (text) => {
    setIsLoading(true)
    setError(null)
    setResults([])
    setSearchMeta(null)

    try {
      const data = await apiSearchByText(text)
      const products = normaliseResults(data)
      setResults(products)
      setSearchMeta({
        totalResults: products.length,
        searchType: 'text',
        query: text,
        searchId: data?.search_id,
        timestamp: Date.now(),
      })
    } catch (err) {
      setError(err.message || 'Failed to search. Please try again.')
      setResults([])
    } finally {
      setIsLoading(false)
    }
  }, [])

  const clearResults = useCallback(() => {
    setResults([])
    setError(null)
    setSearchMeta(null)
  }, [])

  return {
    results,
    isLoading,
    error,
    searchMeta,
    searchByImage: handleSearchByImage,
    searchMultimodal: handleSearchMultimodal,
    searchByText: handleSearchByText,
    clearResults,
  }
}

export default useSearch
