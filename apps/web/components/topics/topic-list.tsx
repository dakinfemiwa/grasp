import Link from "next/link";

import { LEVEL_LABEL } from "@/components/topics/levels";
import { Badge } from "@/components/ui/badge";
import type { TopicProgress } from "@/lib/api";

const CONFIDENCE = {
  not_enough: "Not enough to say yet",
  developing: "Developing",
  secure: "Looking secure",
} as const;

export function progressLine(t: TopicProgress): string {
  if (!t.questions) return "Not started";
  const count = `${t.questions} ${t.questions === 1 ? "question" : "questions"}`;
  const when = t.last_at
    ? ` · last on ${new Date(t.last_at).toLocaleDateString(undefined, { day: "numeric", month: "short" })}`
    : "";
  return `${t.confidence ? `${CONFIDENCE[t.confidence]} · ` : ""}${count}${when}`;
}

export function TopicList({ topics }: { topics: TopicProgress[] }) {
  return (
    <ul className="divide-y divide-rule border-y border-rule">
      {topics.map((t) => (
        <li key={t.slug}>
          <Link
            href={`/practice/${t.slug}`}
            className="group flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1 py-4"
          >
            <div className="min-w-0">
              <span className="block font-serif text-lg group-hover:underline group-hover:underline-offset-4">
                {t.title}
              </span>
              <div className="my-1 flex flex-wrap gap-1.5">
                {t.levels.map((level) => (
                  <Badge key={level} variant="muted">
                    {LEVEL_LABEL[level]}
                  </Badge>
                ))}
              </div>
              <span className="block text-sm text-muted">{t.description}</span>
            </div>
            <span className="text-sm text-muted">{progressLine(t)}</span>
          </Link>
        </li>
      ))}
    </ul>
  );
}
