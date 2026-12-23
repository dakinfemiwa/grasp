import { SiteHeader } from "@/components/site-header";
import { TopicPractice } from "@/components/topics/topic-practice";

export default async function TopicPage({ params }: { params: Promise<{ topic: string }> }) {
  const { topic } = await params;
  return (
    <>
      <SiteHeader />
      <main className="mx-auto max-w-3xl px-5 py-10 sm:px-8">
        <TopicPractice slug={topic} />
      </main>
    </>
  );
}
