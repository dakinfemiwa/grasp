import { EvidenceTable } from "@/components/evidence";
import { SkillsSummary } from "@/components/skills-summary";
import { SiteHeader } from "@/components/site-header";
import { TopicMenu } from "@/components/topics/topic-menu";

export default function ProgressPage() {
  return (
    <>
      <SiteHeader />
      <main className="mx-auto max-w-4xl px-5 py-10 sm:px-8">
        <h1 className="font-serif text-3xl font-semibold tracking-tight">Progress</h1>
        <p className="mt-3 max-w-xl leading-7 text-muted">
          What you have practised, by topic, with the detail behind it below.
        </p>
        <div className="mt-8">
          <TopicMenu />
        </div>
        <div className="mt-14 border-t border-rule pt-8">
          <EvidenceTable />
        </div>
        <div className="mt-14 border-t border-rule pt-8">
          <SkillsSummary />
        </div>
      </main>
    </>
  );
}
