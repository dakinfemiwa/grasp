import type { Metadata } from "next";

import { EvidenceTable } from "@/components/evidence";
import { PageShell } from "@/components/page-shell";
import { SkillsSummary } from "@/components/skills-summary";
import { PractisedTopics } from "@/components/topics/practised-topics";

export const metadata: Metadata = { title: "Progress" };

export default function ProgressPage() {
  return (
    <PageShell title="Progress" intro="What you have practised, by topic, with the detail behind it below.">
      <div className="mt-10 space-y-12">
        <PractisedTopics />
        <EvidenceTable />
        <SkillsSummary />
      </div>
    </PageShell>
  );
}
