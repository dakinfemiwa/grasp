import { Button } from "@/components/ui/button";
import { Loading } from "@/components/ui/loading";
import { ErrorNotice } from "@/components/ui/notice";

export function LoadState({ error, retry, label, rows }: { error: string | null; retry: () => void; label?: string; rows?: number }) {
  if (!error) return <Loading label={label} rows={rows} />;
  return (
    <div>
      <ErrorNotice>{error}</ErrorNotice>
      <Button className="mt-3" variant="outline" onClick={retry}>
        Try again
      </Button>
    </div>
  );
}
