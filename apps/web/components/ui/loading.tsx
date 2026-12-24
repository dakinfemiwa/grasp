/** The shape of a ruled list while it loads, with the wait described in words. */
export function Loading({ label = "Loading…", rows = 3 }: { label?: string; rows?: number }) {
  return (
    <div>
      <p role="status" className="text-sm text-muted">{label}</p>
      <div aria-hidden className="mt-4 animate-pulse border-t border-rule">
        {Array.from({ length: rows }, (_, i) => (
          <div key={i} className="flex h-20 items-center border-b border-rule">
            <div className="h-3 rounded-sm bg-sunk" style={{ width: `${[45, 60, 35, 52][i % 4]}%` }} />
          </div>
        ))}
      </div>
    </div>
  );
}
