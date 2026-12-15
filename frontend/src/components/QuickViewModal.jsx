import { Dialog, DialogContent } from "./ui/dialog";
import { Progress } from "./ui/progress";
import { Badge } from "./ui/badge";
import { ArrowLeftRight, ImageOff } from "lucide-react";

export const QuickViewModal = ({ open, onClose, product, queryPreview, queryText }) => {
  if (!product) return null;
  return (
    <Dialog open={open} onOpenChange={(o) => !o && onClose()}>
      <DialogContent
        data-testid="quick-view-modal"
        className="max-w-4xl overflow-hidden border-slate-200/70 bg-white/95 p-0 backdrop-blur-xl"
      >
        <div className="grid md:grid-cols-2">
          {/* Query side */}
          <div className="flex flex-col border-b border-slate-100 bg-slate-50/70 p-6 md:border-b-0 md:border-r">
            <span className="text-xs font-medium uppercase tracking-[0.2em] text-slate-400">
              Your Query
            </span>
            <div className="mt-3 flex flex-1 items-center justify-center overflow-hidden rounded-xl bg-white ring-1 ring-slate-200">
              {queryPreview ? (
                <img src={queryPreview} alt="query" className="max-h-64 w-full object-contain" />
              ) : (
                <div className="flex h-48 flex-col items-center justify-center text-slate-300">
                  <ImageOff className="h-10 w-10" />
                  <span className="mt-2 text-sm">Text-only search</span>
                </div>
              )}
            </div>
            {queryText && (
              <p className="mt-3 rounded-lg bg-white px-3 py-2 text-sm italic text-slate-600 ring-1 ring-slate-100">
                "{queryText}"
              </p>
            )}
          </div>

          {/* Product side */}
          <div className="flex flex-col p-6">
            <div className="mb-3 flex items-center gap-2 text-xs font-medium uppercase tracking-[0.2em] text-indigo-500">
              <ArrowLeftRight className="h-3.5 w-3.5" /> Best Match
            </div>
            <div className="overflow-hidden rounded-xl bg-white ring-1 ring-slate-200">
              <img src={product.image_url} alt={product.name} className="h-64 w-full object-contain p-2" />
            </div>
            <Badge className="mt-4 w-fit bg-slate-100 text-slate-600 hover:bg-slate-100">
              {product.category}
            </Badge>
            <h2 className="mt-2 font-heading text-2xl font-semibold text-slate-900">{product.name}</h2>
            <p className="mt-1 text-sm text-slate-500">{product.description}</p>
            <div className="mt-4 text-2xl font-semibold text-slate-900">
              ${product.price != null ? Number(product.price).toFixed(2) : '0.00'}
            </div>

            {product.match_score != null && (
              <div className="mt-4">
                <div className="mb-1 flex items-center justify-between text-sm">
                  <span className="text-slate-500">Similarity confidence</span>
                  <span className="font-semibold text-indigo-600">{product.match_score}%</span>
                </div>
                <Progress value={product.match_score} className="h-2" />
              </div>
            )}
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
};
