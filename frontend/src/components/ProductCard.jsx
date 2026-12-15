import { motion } from "framer-motion";
import { Eye } from "lucide-react";

export const ProductCard = ({ product, index = 0, onQuickView, showMatch = false }) => {
  return (
    <motion.div
      initial={{ opacity: 0, y: 18 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4, delay: Math.min(index * 0.05, 0.4), ease: "easeOut" }}
      className="group relative flex flex-col overflow-hidden rounded-2xl border border-slate-200/60 bg-white shadow-sm transition-transform duration-300 ease-out hover:-translate-y-1 hover:shadow-xl"
      data-testid={`product-card-${product.id}`}
    >
      <div className="relative aspect-square overflow-hidden bg-white">
        <img
          src={product.image_url}
          alt={product.name}
          loading="lazy"
          className="h-full w-full object-contain p-3 transition-transform duration-500 group-hover:scale-105"
        />
        {showMatch && product.match_score != null && (
          <div
            data-testid={`match-badge-${product.id}`}
            className="absolute right-3 top-3 rounded-full bg-white/90 px-3 py-1 text-xs font-semibold text-indigo-600 shadow-sm backdrop-blur-md"
          >
            {product.match_score}% Match
          </div>
        )}
        <div className="absolute inset-x-0 bottom-0 flex translate-y-full items-center justify-center bg-gradient-to-t from-slate-900/60 to-transparent p-3 transition-transform duration-300 group-hover:translate-y-0">
          <button
            onClick={() => onQuickView?.(product)}
            data-testid={`quick-view-btn-${product.id}`}
            className="flex items-center gap-2 rounded-full bg-white/95 px-4 py-2 text-sm font-medium text-slate-800 shadow-lg backdrop-blur transition-transform active:scale-95"
          >
            <Eye className="h-4 w-4" /> Quick View
          </button>
        </div>
      </div>

      <div className="flex flex-1 flex-col p-4">
        <span className="text-xs font-medium uppercase tracking-wider text-slate-400">
          {product.category}
        </span>
        <h3 className="mt-1 line-clamp-1 font-heading text-base font-semibold text-slate-900">
          {product.name}
        </h3>
        <p className="mt-1 line-clamp-2 text-sm text-slate-500">{product.description}</p>
        <div className="mt-3 flex items-center justify-between">
          <span className="text-lg font-semibold text-slate-900">
            ${product.price != null ? Number(product.price).toFixed(2) : '0.00'}
          </span>
          {showMatch && product.match_score != null && (
            <div className="flex items-center gap-1.5">
              <div className="h-1.5 w-16 overflow-hidden rounded-full bg-slate-100">
                <div
                  className="h-full rounded-full bg-gradient-to-r from-indigo-500 to-violet-500"
                  style={{ width: `${product.match_score}%` }}
                />
              </div>
            </div>
          )}
        </div>
      </div>
    </motion.div>
  );
};

export default ProductCard;
