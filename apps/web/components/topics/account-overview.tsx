"use client";

import { useUser } from "@clerk/nextjs";
import Link from "next/link";

import { TopicList } from "@/components/topics/topic-list";
import { useOverview } from "@/components/topics/use-overview";
import { buttonVariants } from "@/components/ui/button";

export function AccountOverview() {
  const { user } = useUser();
  const { overview, error } = useOverview();
  const recent = overview?.recent.flatMap((slug) => overview.topics.filter((t) => t.slug === slug)) ?? [];
  const questions = overview?.topics.reduce((n, t) => n + t.questions, 0) ?? 0;

  return (
    <>
      <h1 className="font-serif text-3xl font-semibold tracking-tight">
        {user?.username ? `Hello, ${user.username}` : "Your overview"}
      </h1>
      {error && <p role="alert" className="mt-4 text-sm text-bad">{error}</p>}
      {!overview && !error && <p className="mt-4 text-sm text-muted">Loading…</p>}
      {overview && (
        <>
          <p className="mt-3 text-muted">
            {questions
              ? `You have answered ${questions} ${questions === 1 ? "question" : "questions"}.`
              : "You haven’t answered any questions yet."}
          </p>
          <Link href={recent[0] ? `/practice/${recent[0].slug}` : "/practice"} className={`${buttonVariants()} mt-6`}>
            {recent[0] ? `Continue ${recent[0].title.toLowerCase()}` : "Choose a topic"}
          </Link>

          {recent.length > 0 && (
            <section aria-labelledby="recent-heading" className="mt-12">
              <h2 id="recent-heading" className="mb-3 font-serif text-xl font-semibold tracking-tight">
                Recent topics
              </h2>
              <TopicList topics={recent} />
            </section>
          )}

          <p className="mt-8 max-w-xl text-sm leading-6 text-muted">
            {overview.adaptive_enabled ? (
              "Confidence is Grasp’s estimate from your recent answers. It can be wrong and is not a grade."
            ) : (
              <>
                Grasp is not estimating your confidence.{" "}
                <Link href="/settings" className="text-accent underline underline-offset-4">
                  Turn on adaptive practice
                </Link>{" "}
                if you want it to.
              </>
            )}
          </p>
        </>
      )}
    </>
  );
}
