import { ChevronRight } from "lucide-react";
import Link from "next/link";

import { LEVEL_LABEL } from "@/components/topics/levels";
import { practiceStatus } from "@/components/topics/topic-list";
import type { TopicProgress } from "@/lib/api";
import { groupByDomain } from "@/lib/curriculum";

function TopicRow({ topic }: { topic: TopicProgress }) {
  return (
    <Link
      href={`/practice/${topic.slug}`}
      className="group flex items-center gap-x-4 px-4 py-4 transition-colors hover:bg-accent-soft focus-visible:bg-accent-soft active:bg-accent-soft focus-visible:-outline-offset-2 sm:px-5"
    >
      <span className="flex min-w-0 flex-1 flex-col gap-x-4 gap-y-1 lg:flex-row lg:items-center lg:justify-between">
        <span className="min-w-0 max-w-sm">
          <span className="block font-heading font-medium">{topic.title}</span>
          <span className="mt-0.5 block text-sm leading-6 text-muted">{topic.description}</span>
          <span className="mt-1 block text-xs text-muted">
            {topic.levels.map((level) => LEVEL_LABEL[level]).join(" · ")}
          </span>
        </span>
        <span className="shrink-0 text-sm text-muted lg:text-right">{practiceStatus(topic)}</span>
      </span>
      <span className="flex shrink-0 items-center justify-end gap-1.5 text-sm font-medium text-accent md:w-24">
        {topic.questions ? "Continue" : "Start"}
        <ChevronRight aria-hidden className="size-4 transition-transform group-hover:translate-x-0.5" />
      </span>
    </Link>
  );
}

/** Every topic, grouped by area of mathematics: the area on the left, its topics on the right. */
export function TopicCatalogue({ topics }: { topics: TopicProgress[] }) {
  return (
    <div className="space-y-10">
      {groupByDomain(topics).map((domain, i) => (
        <section key={domain.title} aria-labelledby={`domain-${i}`} className="grid gap-x-10 gap-y-3 md:grid-cols-[10rem_minmax(0,1fr)] lg:grid-cols-[12rem_minmax(0,1fr)]">
          <h2 id={`domain-${i}`} className="font-heading text-lg font-semibold leading-7 md:pt-4">
            {domain.title}
          </h2>
          <ul className="divide-y divide-rule overflow-hidden rounded-md border border-rule bg-surface">
            {domain.topics.map((t) => (
              <li key={t.slug}>
                <TopicRow topic={t} />
              </li>
            ))}
          </ul>
        </section>
      ))}
    </div>
  );
}
