import Link from "next/link";

import { LEVEL_LABEL } from "@/components/topics/levels";
import { Badge } from "@/components/ui/badge";
import type { TopicLevel, TopicProgress } from "@/lib/api";

const CONFIDENCE = {
  not_enough: "Not enough to say yet",
  developing: "Developing",
  secure: "Looking secure",
} as const;

/** "7 questions · last on 23 Dec", or "Not started". */
export function practiceStatus(t: TopicProgress): string {
  if (!t.questions) return "Not started";
  const count = `${t.questions} ${t.questions === 1 ? "question" : "questions"}`;
  const when = t.last_at
    ? ` · last\u00a0on\u00a0${new Date(t.last_at).toLocaleDateString("en-GB", { day: "numeric", month: "short" }).replace(" ", "\u00a0")}`
    : "";
  return count + when;
}

export function LevelBadges({ levels }: { levels: TopicLevel[] }) {
  return (
    <span className="flex flex-wrap gap-1.5">
      {levels.map((level) => (
        <Badge key={level} variant="muted">
          {LEVEL_LABEL[level]}
        </Badge>
      ))}
    </span>
  );
}

/** Topics the student has practised, with the confidence label when adaptive practice is on. */
export function TopicList({ topics }: { topics: TopicProgress[] }) {
  return (
    <ul className="divide-y divide-rule border-y border-rule">
      {topics.map((t) => (
        <li key={t.slug}>
          <Link
            href={`/practice/${t.slug}`}
            // The highlight reaches past the text, which stays in line with the rules.
            // Wide enough: status sits opposite the title. Phones: it comes last.
            className="group -mx-3 grid gap-x-6 px-3 py-4 transition-colors hover:bg-accent-soft focus-visible:bg-accent-soft focus-visible:-outline-offset-2 active:bg-accent-soft sm:grid-cols-[minmax(0,1fr)_auto] sm:items-baseline"
          >
            <span className="font-heading text-lg">
              {t.title}
            </span>
            <span className="order-last mt-1 text-sm text-muted sm:order-none sm:mt-0">
              {t.questions > 0 && t.confidence && `${CONFIDENCE[t.confidence]} · `}
              {practiceStatus(t)}
            </span>
            <span className="my-1 sm:col-span-2">
              <LevelBadges levels={t.levels} />
            </span>
            <span className="text-sm leading-6 text-muted sm:col-span-2">{t.description}</span>
          </Link>
        </li>
      ))}
    </ul>
  );
}
