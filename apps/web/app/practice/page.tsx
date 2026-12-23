import { SiteHeader } from "@/components/site-header";
import { TopicMenu } from "@/components/topics/topic-menu";

export default function PracticePage() {
  return (
    <>
      <SiteHeader />
      <main className="mx-auto max-w-3xl px-5 py-10 sm:px-8">
        <h1 className="font-serif text-3xl font-semibold tracking-tight">Practice</h1>
        <p className="mt-3 max-w-xl leading-7 text-muted">
          Pick a topic and answer as many questions as you like.
        </p>
        <div className="mt-8">
          <TopicMenu />
        </div>
      </main>
    </>
  );
}
