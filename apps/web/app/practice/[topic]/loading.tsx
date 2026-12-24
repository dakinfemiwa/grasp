import { PageShell } from "@/components/page-shell";
import { Loading } from "@/components/ui/loading";

export default function TopicLoading() {
  return (
    <PageShell>
      <Loading label="Opening topic…" />
    </PageShell>
  );
}
