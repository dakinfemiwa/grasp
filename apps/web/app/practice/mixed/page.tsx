import type { Metadata } from "next";

import { PageShell } from "@/components/page-shell";
import { MixedPractice } from "@/components/topics/mixed-practice";

export const metadata: Metadata = { title: "Mixed practice" };

export default function MixedPracticePage() {
  return (
    <PageShell>
      <MixedPractice />
    </PageShell>
  );
}
