import { Routes, Route, useLocation, Navigate } from 'react-router-dom'
import { Toaster } from 'sonner'
import Navbar from './components/Navbar.jsx'
import SearchResults from './pages/SearchResults.jsx'
import ProductDetail from './pages/ProductDetail.jsx'
import AdminDashboard from './pages/AdminDashboard.jsx'
import Home from './pages/Home.jsx'
import Catalog from './pages/Catalog.jsx'
import './App.css'

function App() {
  const location = useLocation()

  return (
    <div className="app">
      <Toaster position="top-center" richColors />
      <Navbar />
      <main className="app-main" key={location.pathname}>
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/catalog" element={<Catalog />} />
          <Route path="/browse" element={<Navigate to="/catalog" replace />} />
          <Route path="/search" element={<SearchResults />} />
          <Route path="/product/:id" element={<ProductDetail />} />
          <Route path="/admin" element={<AdminDashboard />} />
        </Routes>
      </main>
    </div>
  )
}

export default App
