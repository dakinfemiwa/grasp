import { PageShell } from "@/components/page-shell";
import { SectionTitle } from "@/components/ui/heading";

export const CONTACT = "[PRIVACY CONTACT]"; // owner to fill in before release
const UPDATED = "23 December 2026";

export function LegalPage({ title, sections }: { title: string; sections: [string, React.ReactNode][] }) {
  return (
    <PageShell title={title}>
      <p className="mt-2 text-sm text-muted">Draft, not yet approved. Last updated {UPDATED}.</p>
      {sections.map(([heading, body]) => (
        <section key={heading} className="mt-8">
          <SectionTitle>{heading}</SectionTitle>
          <div className="mt-2 max-w-2xl space-y-3 text-sm leading-6 [&_li]:ml-5 [&_li]:list-disc">{body}</div>
        </section>
      ))}
    </PageShell>
  );
}
