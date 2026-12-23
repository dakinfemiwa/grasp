import { Button } from "@/components/ui/button";

export function LoadState({ error, retry }: { error: string | null; retry: () => void }) {
  if (!error) return <p role="status" className="text-sm text-muted">Loading…</p>;
  return (
    <div>
      <p role="alert" className="text-sm text-bad">{error}</p>
      <Button className="mt-3" variant="outline" onClick={retry}>
        Try again
      </Button>
    </div>
  );
}
