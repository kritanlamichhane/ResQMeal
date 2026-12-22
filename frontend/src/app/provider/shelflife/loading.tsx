export default function ShelfLifeLoading() {
  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-8 animate-pulse">
      <div className="h-12 w-72 bg-neutral-200 rounded-2xl" />
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {[1, 2, 3, 4].map((n) => (
          <div key={n} className="h-32 bg-neutral-100 rounded-3xl border border-neutral-200" />
        ))}
      </div>
      <div className="h-72 bg-neutral-100 rounded-3xl border border-neutral-200" />
      <div className="h-80 bg-neutral-100 rounded-3xl border border-neutral-200" />
    </div>
  );
}
