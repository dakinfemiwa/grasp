"use client";

import Link from "next/link";
import { Suspense } from "react";

import { PracticeSession } from "@/components/practice/practice-session";
import { LEVEL_LABEL } from "@/components/topics/levels";
import { LoadState } from "@/components/topics/load-state";
import { useOverview } from "@/components/topics/use-overview";
import { Badge } from "@/components/ui/badge";
import { WorkingsSession } from "@/components/workings/workings-session";

export function TopicPractice({ slug }: { slug: string }) {
  const { overview, error, retry } = useOverview();
  if (!overview) return <LoadState error={error} retry={retry} />;
  const topic = overview.topics.find((t) => t.slug === slug);

  return (
    <>
      <Link href="/practice" className="text-sm text-muted underline underline-offset-4 hover:text-ink">
        All topics
      </Link>
      <h1 className="mt-3 font-serif text-3xl font-semibold tracking-tight">
        {topic ? topic.title : "Topic not found"}
      </h1>
      {topic && (
        <>
          <div className="mt-2 flex flex-wrap gap-1.5">
            {topic.levels.map((level) => (
              <Badge key={level} variant="muted">
                {LEVEL_LABEL[level]}
              </Badge>
            ))}
          </div>
          <p className="mt-3 max-w-xl leading-7 text-muted">{topic.description}</p>
          <div className="mt-8">
            {topic.kind === "model" ? (
              <PracticeSession key={topic.slug} templateId={topic.sources[0]} />
            ) : (
              <Suspense fallback={<p className="text-sm text-muted">Loading…</p>}>
                <WorkingsSession key={topic.slug} families={topic.sources} />
              </Suspense>
            )}
          </div>
        </>
      )}
    </>
  );
}
