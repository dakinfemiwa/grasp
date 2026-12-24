import { SectionTitle } from "@/components/ui/heading";

/** One ruled section of the settings page. */
export function SettingsSection({ id, title, children }: { id: string; title: string; children: React.ReactNode }) {
  return (
    <section aria-labelledby={id} className="py-8">
      <SectionTitle id={id}>{title}</SectionTitle>
      <div className="mt-2 max-w-xl text-sm leading-6">{children}</div>
    </section>
  );
}
