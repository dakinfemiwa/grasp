import { EvidenceTable } from "@/components/evidence";
import { SiteHeader } from "@/components/site-header";

export default function ProgressPage() {
  return (
    <>
      <SiteHeader />
      <main className="mx-auto max-w-4xl px-5 py-10 sm:px-8">
        <h1 className="font-serif text-3xl font-semibold tracking-tight">Progress</h1>
        <p className="mt-3 max-w-xl leading-7 text-muted">
          Every marked step of every attempt is recorded against the objective it assesses.
        </p>
        <div className="mt-8">
          <EvidenceTable />
        </div>
      </main>
    </>
  );
}
