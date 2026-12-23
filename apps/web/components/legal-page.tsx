import { SiteHeader } from "@/components/site-header";

export const CONTACT = "[PRIVACY CONTACT]"; // owner to fill in before release
const UPDATED = "23 December 2026";

export function LegalPage({ title, sections }: { title: string; sections: [string, React.ReactNode][] }) {
  return (
    <>
      <SiteHeader />
      <main className="mx-auto max-w-3xl px-5 py-10 sm:px-8">
        <h1 className="font-serif text-3xl font-semibold tracking-tight">{title}</h1>
        <p className="mt-2 text-sm text-muted">Draft, not yet approved. Last updated {UPDATED}.</p>
        {sections.map(([heading, body]) => (
          <section key={heading} className="mt-8">
            <h2 className="font-serif text-xl font-semibold tracking-tight">{heading}</h2>
            <div className="mt-2 space-y-3 text-sm leading-6 [&_li]:ml-5 [&_li]:list-disc">{body}</div>
          </section>
        ))}
      </main>
    </>
  );
}
