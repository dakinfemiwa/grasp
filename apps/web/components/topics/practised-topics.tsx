"use client";

import Link from "next/link";

import { LoadState } from "@/components/topics/load-state";
import { TopicList } from "@/components/topics/topic-list";
import { useOverview } from "@/components/topics/use-overview";
import { buttonVariants } from "@/components/ui/button";
import { SectionTitle } from "@/components/ui/heading";

export function PractisedTopics() {
  const { overview, error, retry } = useOverview();
  const practised = overview?.topics.filter((t) => t.questions > 0) ?? [];
  return (
    <section aria-labelledby="topics-heading">
      <SectionTitle id="topics-heading" className="mb-3">
        Topics practised{overview && ` (${practised.length} of ${overview.topics.length})`}
      </SectionTitle>
      {!overview ? (
        <LoadState error={error} retry={retry} label="Loading your topics…" />
      ) : practised.length ? (
        <TopicList topics={practised} />
      ) : (
        <div className="border-t border-rule pt-4">
          <p className="mb-4 text-sm text-muted">Nothing here yet. Topics appear once you have answered a question.</p>
          <Link href="/practice" className={buttonVariants()}>
            Choose a topic
          </Link>
        </div>
      )}
    </section>
  );
}
