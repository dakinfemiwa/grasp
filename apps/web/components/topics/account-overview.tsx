"use client";

import { useUser } from "@clerk/nextjs";
import Link from "next/link";

import { LoadState } from "@/components/topics/load-state";
import { TopicList } from "@/components/topics/topic-list";
import { useOverview } from "@/components/topics/use-overview";
import { buttonVariants } from "@/components/ui/button";
import { PageTitle, SectionTitle } from "@/components/ui/heading";
import { cn } from "@/lib/utils";

export function AccountOverview() {
  const { user } = useUser();
  const { overview, error, retry } = useOverview();
  const recent = overview?.recent.flatMap((slug) => overview.topics.filter((t) => t.slug === slug)) ?? [];
  const questions = overview?.topics.reduce((n, t) => n + t.questions, 0) ?? 0;
  const latest = recent[0];

  return (
    <>
      <PageTitle>{user?.username ? `Hello, ${user.username}` : "Your overview"}</PageTitle>
      {!overview && (
        <div className="mt-4">
          <LoadState error={error} retry={retry} label="Loading your overview…" />
        </div>
      )}
      {overview && (
        <>
          <p className="mt-3 leading-7 text-muted">
            {questions
              ? `You have answered ${questions} ${questions === 1 ? "question" : "questions"}.`
              : "You haven’t answered any questions yet."}
          </p>

          <Link href={latest ? `/practice/${latest.slug}` : "/practice"} className={cn(buttonVariants(), "mt-6 max-w-full")}>
            <span className="truncate">{latest ? `Continue ${latest.title.toLowerCase()}` : "Choose a topic"}</span>
          </Link>

          {recent.length > 0 && (
            <section aria-labelledby="recent-heading" className="mt-12">
              <SectionTitle id="recent-heading" className="mb-3">
                Recent topics
              </SectionTitle>
              <TopicList topics={recent} />
            </section>
          )}

          <p className="mt-8 max-w-xl text-sm leading-6 text-muted">
            {overview.adaptive_enabled ? (
              "Confidence is Grasp’s estimate from your recent answers. It can be wrong and is not a grade."
            ) : (
              <>
                Grasp is not estimating your confidence.{" "}
                <Link href="/settings" className="text-link">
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
