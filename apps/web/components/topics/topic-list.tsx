import Link from "next/link";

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
            <span className="min-w-0">
              <span className="block font-serif text-lg group-hover:underline group-hover:underline-offset-4">
                {t.title}
              </span>
              <span className="block text-sm text-muted">{t.description}</span>
            </span>
            <span className="text-sm text-muted">{progressLine(t)}</span>
          </Link>
        </li>
      ))}
    </ul>
  );
}
