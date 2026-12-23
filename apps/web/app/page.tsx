import { SiteHeader } from "@/components/site-header";
import { AccountOverview } from "@/components/topics/account-overview";

export default function Home() {
  return (
    <>
      <SiteHeader />
      <main className="mx-auto max-w-3xl px-5 py-10 sm:px-8">
        <AccountOverview />
      </main>
    </>
  );
}
