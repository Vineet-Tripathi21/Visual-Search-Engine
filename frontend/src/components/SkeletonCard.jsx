export const SkeletonCard = () => (
  <div className="flex flex-col overflow-hidden rounded-2xl border border-slate-200/60 bg-white shadow-sm">
    <div className="aspect-square w-full animate-pulse bg-slate-200" />
    <div className="space-y-3 p-4">
      <div className="h-3 w-1/3 animate-pulse rounded-full bg-slate-200" />
      <div className="h-4 w-3/4 animate-pulse rounded-full bg-slate-200" />
      <div className="h-3 w-full animate-pulse rounded-full bg-slate-100" />
      <div className="flex items-center justify-between pt-1">
        <div className="h-5 w-16 animate-pulse rounded-full bg-slate-200" />
        <div className="h-2 w-16 animate-pulse rounded-full bg-slate-100" />
      </div>
    </div>
  </div>
);
