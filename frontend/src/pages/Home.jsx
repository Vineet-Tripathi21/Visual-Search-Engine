import { useState } from "react";
import { motion } from "framer-motion";
import { Sparkles, Wand2, ScanSearch, X } from "lucide-react";
import { toast } from "sonner";
import { FloatingSearchBar } from "../components/FloatingSearchBar";
import { ProductCard } from "../components/ProductCard";
import { SkeletonCard } from "../components/SkeletonCard";
import { QuickViewModal } from "../components/QuickViewModal";
import { searchProducts } from "../lib/api";

export default function Home() {
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState(null);
  const [queryMeta, setQueryMeta] = useState({ preview: null, text: "" });
  const [quickView, setQuickView] = useState(null);

  const handleSearch = async (formData, meta) => {
    setLoading(true);
    setQueryMeta(meta);
    try {
      const data = await searchProducts(formData);
      setResults(data.results);
      toast.success(`Found ${data.results.length} matching products`);
    } catch (e) {
      toast.error("Search failed. Please try again.");
      setResults([]);
    } finally {
      setLoading(false);
    }
  };

  const reset = () => {
    setResults(null);
    setQueryMeta({ preview: null, text: "" });
  };

  return (
    <div className="bg-aurora min-h-screen pb-40">
      <div className="mx-auto max-w-7xl px-5 sm:px-8">
        {/* Hero */}
        <section className="pt-16 text-center sm:pt-24">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5 }}
            className="mx-auto max-w-3xl"
          >
            <div className="mx-auto mb-6 flex w-fit items-center gap-2 rounded-full bg-white px-4 py-1.5 text-sm text-slate-600 shadow-sm ring-1 ring-slate-200/70">
              <Sparkles className="h-4 w-4 text-indigo-500" />
              Multimodal CLIP + FAISS visual search
            </div>
            <h1 className="font-heading text-4xl font-semibold leading-[1.05] tracking-tighter text-slate-900 sm:text-5xl lg:text-6xl">
              Find products the way <br className="hidden sm:block" />
              you <span className="text-gradient">see</span> them
            </h1>
            <p className="mx-auto mt-5 max-w-xl text-base leading-relaxed text-slate-500 sm:text-lg">
              Drop an image, type a description, or blend both. Our visual engine ranks the closest
              matches from the catalog in real time.
            </p>
          </motion.div>

          {!results && !loading && (
            <motion.div
              initial={{ opacity: 0, scale: 0.96 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ duration: 0.5, delay: 0.15 }}
              className="mx-auto mt-14 grid max-w-3xl gap-4 sm:grid-cols-3"
            >
              {[
                { icon: ScanSearch, title: "Drop an image", desc: "Upload or drag a photo of what you want." },
                { icon: Wand2, title: "Add keywords", desc: "Refine with text like 'white leather'." },
                { icon: Sparkles, title: "Blend weights", desc: "Tune image vs. text influence live." },
              ].map((s, i) => (
                <div
                  key={i}
                  className="rounded-2xl border border-slate-200/60 bg-white/70 p-5 text-left backdrop-blur"
                >
                  <div className="mb-3 flex h-10 w-10 items-center justify-center rounded-xl bg-indigo-50 text-indigo-600">
                    <s.icon className="h-5 w-5" />
                  </div>
                  <h3 className="font-heading font-semibold text-slate-900">{s.title}</h3>
                  <p className="mt-1 text-sm text-slate-500">{s.desc}</p>
                </div>
              ))}
            </motion.div>
          )}
        </section>

        {/* Results */}
        {(loading || results) && (
          <section className="mt-14" data-testid="results-section">
            <div className="mb-6 flex items-center justify-between">
              <div className="flex items-center gap-3">
                {queryMeta.preview && (
                  <img
                    src={queryMeta.preview}
                    alt="query"
                    className="h-12 w-12 rounded-xl object-cover ring-2 ring-indigo-200"
                  />
                )}
                <div className="text-left">
                  <h2 className="font-heading text-xl font-semibold text-slate-900">
                    {loading ? "Searching catalog…" : "Top matches"}
                  </h2>
                  {queryMeta.text && (
                    <p className="text-sm text-slate-500">for "{queryMeta.text}"</p>
                  )}
                </div>
              </div>
              {results && (
                <button
                  onClick={reset}
                  data-testid="clear-results-btn"
                  className="flex items-center gap-1.5 rounded-full bg-white px-4 py-2 text-sm font-medium text-slate-600 ring-1 ring-slate-200 transition-colors hover:text-slate-900"
                >
                  <X className="h-4 w-4" /> Clear
                </button>
              )}
            </div>

            <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 lg:gap-8">
              {loading
                ? Array.from({ length: 8 }).map((_, i) => <SkeletonCard key={i} />)
                : results.map((p, i) => (
                    <ProductCard
                      key={p.id}
                      product={p}
                      index={i}
                      showMatch
                      onQuickView={setQuickView}
                    />
                  ))}
            </div>

            {results && results.length === 0 && (
              <p className="py-16 text-center text-slate-500">No matches found. Try different keywords.</p>
            )}
          </section>
        )}
      </div>

      <FloatingSearchBar onSearch={handleSearch} loading={loading} />

      <QuickViewModal
        open={!!quickView}
        onClose={() => setQuickView(null)}
        product={quickView}
        queryPreview={queryMeta.preview}
        queryText={queryMeta.text}
      />
    </div>
  );
}
