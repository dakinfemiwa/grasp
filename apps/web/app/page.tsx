import { PageShell } from "@/components/page-shell";
import { AccountOverview } from "@/components/topics/account-overview";

export default function Home() {
  return (
    <PageShell width="overview">
      <AccountOverview />
    </PageShell>
  );
}
