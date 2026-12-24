import { PageShell } from "@/components/page-shell";
import { TopicPractice } from "@/components/topics/topic-practice";

export default async function TopicPage({ params }: { params: Promise<{ topic: string }> }) {
  const { topic } = await params;
  return (
    <PageShell>
      <TopicPractice slug={topic} />
    </PageShell>
  );
}
