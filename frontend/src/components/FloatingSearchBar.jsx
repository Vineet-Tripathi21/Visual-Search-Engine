import { useRef, useState, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { ImagePlus, Search, Sliders, X, Loader2 } from "lucide-react";
import { Slider } from "./ui/slider";
import { Button } from "./ui/button";

export const FloatingSearchBar = ({ onSearch, loading }) => {
  const [text, setText] = useState("");
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [dragging, setDragging] = useState(false);
  const [showControls, setShowControls] = useState(false);
  const [imageWeight, setImageWeight] = useState(50);
  const [topK, setTopK] = useState(8);
  const inputRef = useRef(null);
  const containerRef = useRef(null);

  useEffect(() => {
    const handleClickOutside = (event) => {
      if (containerRef.current && !containerRef.current.contains(event.target)) {
        setShowControls(false);
      }
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => {
      document.removeEventListener("mousedown", handleClickOutside);
    };
  }, []);

  const handleFile = (f) => {
    if (!f || !f.type.startsWith("image/")) return;
    setFile(f);
    const url = URL.createObjectURL(f);
    setPreview(url);
  };

  const onDrop = (e) => {
    e.preventDefault();
    setDragging(false);
    handleFile(e.dataTransfer.files?.[0]);
  };

  const clearImage = () => {
    setFile(null);
    setPreview(null);
  };

  const submit = () => {
    if (!text.trim() && !file) return;
    const fd = new FormData();
    fd.append("query_text", text);
    fd.append("image_weight", (imageWeight / 100).toString());
    fd.append("text_weight", ((100 - imageWeight) / 100).toString());
    fd.append("top_k", topK.toString());
    if (file) fd.append("image", file);
    onSearch(fd, { preview, text, imageWeight, topK });
  };

  return (
    <div className="pointer-events-none fixed inset-x-0 bottom-6 z-40 flex justify-center px-4">
      <div ref={containerRef} className="pointer-events-auto w-full max-w-3xl">
        <AnimatePresence>
          {showControls && (
            <motion.div
              initial={{ opacity: 0, y: 16, scale: 0.97 }}
              animate={{ opacity: 1, y: 0, scale: 1 }}
              exit={{ opacity: 0, y: 16, scale: 0.97 }}
              transition={{ duration: 0.25, ease: "easeOut" }}
              className="glass mb-3 rounded-3xl p-5"
              data-testid="search-controls-panel"
            >
              <div className="grid gap-6 sm:grid-cols-2">
                <div>
                  <div className="mb-2 flex items-center justify-between text-xs font-medium uppercase tracking-wider text-slate-500">
                    <span>Text</span>
                    <span>Image</span>
                  </div>
                  <Slider
                    data-testid="weight-slider"
                    value={[imageWeight]}
                    onValueChange={(v) => setImageWeight(v[0])}
                    min={0}
                    max={100}
                    step={5}
                  />
                  <p className="mt-2 text-center text-xs text-slate-500">
                    Blend: <span className="font-semibold text-indigo-600">{100 - imageWeight}% text</span> /{" "}
                    <span className="font-semibold text-violet-600">{imageWeight}% image</span>
                  </p>
                </div>
                <div>
                  <div className="mb-2 flex items-center justify-between text-xs font-medium uppercase tracking-wider text-slate-500">
                    <span>Results</span>
                    <span className="font-semibold text-indigo-600">{topK}</span>
                  </div>
                  <Slider
                    data-testid="count-slider"
                    value={[topK]}
                    onValueChange={(v) => setTopK(v[0])}
                    min={4}
                    max={16}
                    step={1}
                  />
                  <p className="mt-2 text-center text-xs text-slate-500">Number of matches to return</p>
                </div>
              </div>
            </motion.div>
          )}
        </AnimatePresence>

        <motion.div
          onDragOver={(e) => {
            e.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={onDrop}
          animate={{
            boxShadow: dragging
              ? "0 0 0 3px rgba(99,102,241,0.5), 0 12px 40px rgba(79,70,229,0.25)"
              : "0 8px 32px rgba(15,23,42,0.10)",
          }}
          className={`glass flex items-center gap-2 rounded-full p-2 pl-3 transition-colors ${
            dragging ? "bg-indigo-50/80" : ""
          }`}
          data-testid="floating-search-bar"
        >
          <input
            ref={inputRef}
            type="file"
            accept="image/*"
            className="hidden"
            data-testid="image-file-input"
            onChange={(e) => handleFile(e.target.files?.[0])}
          />

          {preview ? (
            <div className="relative h-11 w-11 shrink-0">
              <img
                src={preview}
                alt="query"
                className="h-11 w-11 rounded-full object-cover ring-2 ring-indigo-200"
                data-testid="query-image-thumb"
              />
              <button
                onClick={clearImage}
                data-testid="clear-image-btn"
                className="absolute -right-1 -top-1 flex h-5 w-5 items-center justify-center rounded-full bg-slate-900 text-white shadow"
              >
                <X className="h-3 w-3" />
              </button>
            </div>
          ) : (
            <button
              onClick={() => inputRef.current?.click()}
              data-testid="upload-image-btn"
              className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-slate-100 text-slate-500 transition-colors hover:bg-indigo-100 hover:text-indigo-600"
              title="Upload or drop an image"
            >
              <ImagePlus className="h-5 w-5" />
            </button>
          )}

          <input
            value={text}
            onChange={(e) => setText(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && submit()}
            placeholder="Describe it, or drop an image to find similar products…"
            data-testid="search-text-input"
            className="min-w-0 flex-1 bg-transparent px-2 text-[15px] text-slate-800 placeholder:text-slate-400 focus:outline-none"
          />

          <button
            onClick={() => setShowControls((s) => !s)}
            data-testid="toggle-controls-btn"
            className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-full transition-colors ${
              showControls ? "bg-indigo-100 text-indigo-600" : "text-slate-500 hover:bg-slate-100"
            }`}
            title="Weight & result controls"
          >
            <Sliders className="h-5 w-5" />
          </button>

          <Button
            onClick={submit}
            disabled={loading || (!text.trim() && !file)}
            data-testid="search-submit-btn"
            className="h-11 gap-2 rounded-full bg-gradient-to-r from-indigo-500 to-violet-500 px-5 text-white shadow-lg shadow-indigo-500/30 transition-transform hover:from-indigo-600 hover:to-violet-600 active:scale-95"
          >
            {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Search className="h-4 w-4" />}
            <span className="hidden sm:inline">Search</span>
          </Button>
        </motion.div>
      </div>
    </div>
  );
};
