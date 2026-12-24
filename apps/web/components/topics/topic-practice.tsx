"use client";

import Link from "next/link";
import { Suspense } from "react";

import { PracticeSession } from "@/components/practice/practice-session";
import { LoadState } from "@/components/topics/load-state";
import { LevelBadges } from "@/components/topics/topic-list";
import { useOverview } from "@/components/topics/use-overview";
import { PageTitle } from "@/components/ui/heading";
import { Loading } from "@/components/ui/loading";
import { WorkingsSession } from "@/components/workings/workings-session";

export function TopicPractice({ slug }: { slug: string }) {
  const { overview, error, retry } = useOverview();
  if (!overview) return <LoadState error={error} retry={retry} label="Opening topic…" />;
  const topic = overview.topics.find((t) => t.slug === slug);

  return (
    <>
      <Link
        href="/practice"
        className="inline-block py-1 text-sm text-muted underline underline-offset-4 hover:text-ink pointer-coarse:py-3"
      >
        All topics
      </Link>
      <PageTitle className="mt-2">{topic ? topic.title : "Topic not found"}</PageTitle>
      {topic ? (
        <>
          <div className="mt-2">
            <LevelBadges levels={topic.levels} />
          </div>
          <p className="mt-3 max-w-xl leading-7 text-muted">{topic.description}</p>
          <div className="mt-8">
            {topic.kind === "model" ? (
              <PracticeSession key={topic.slug} templateId={topic.sources[0]} />
            ) : (
              <Suspense fallback={<Loading />}>
                <WorkingsSession key={topic.slug} families={topic.sources} />
              </Suspense>
            )}
          </div>
        </>
      ) : (
        <p className="mt-3 leading-7 text-muted">Choose one from the list of topics instead.</p>
      )}
    </>
  );
}
