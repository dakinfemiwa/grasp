import type { Metadata } from "next";

import { PageShell } from "@/components/page-shell";
import { TopicMenu } from "@/components/topics/topic-menu";

export const metadata: Metadata = { title: "Practice" };

export default function PracticePage() {
  return (
    <PageShell title="Practice" intro="Choose a topic to start or continue. Answer as many questions as you like." width="catalogue">
      <div className="mt-8">
        <TopicMenu />
      </div>
    </PageShell>
  );
}
