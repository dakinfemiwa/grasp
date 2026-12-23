"use client";

import { useState } from "react";

import { FocusPicker } from "@/components/topics/focus-picker";
import { inFocus } from "@/components/topics/levels";
import { LoadState } from "@/components/topics/load-state";
import { TopicList } from "@/components/topics/topic-list";
import { useOverview } from "@/components/topics/use-overview";
import { describeApiError, type LevelFocus, settingsApi, type TopicProgress } from "@/lib/api";
import { useWithToken } from "@/lib/use-practice-api";

const GROUPS: { heading: string; has: (t: TopicProgress) => boolean }[] = [
  { heading: "GCSE", has: (t) => t.levels.some((l) => l !== "a_level") },
  { heading: "A Level", has: (t) => !t.levels.some((l) => l !== "a_level") },
];

export function TopicMenu() {
  const withToken = useWithToken();
  const { overview, error, retry } = useOverview();
  const [chosen, setChosen] = useState<LevelFocus | null>(null);
  const [saveError, setSaveError] = useState<string | null>(null);
  if (!overview) return <LoadState error={error} retry={retry} />;
  const focus = chosen ?? overview.level_focus;

  async function choose(next: LevelFocus) {
    setChosen(next);
    setSaveError(null);
    try {
      await withToken(settingsApi.update, { level_focus: next });
    } catch (e) {
      setSaveError(describeApiError(e));
    }
  }

  const shown = overview.topics.filter((t) => inFocus(t.levels, focus));
  // A topic taught at both levels is listed once: under A Level when that is the focus.
  const groups =
    focus === "all"
      ? GROUPS.map((g) => ({ heading: g.heading, topics: shown.filter(g.has) }))
      : [{ heading: focus === "gcse" ? "GCSE" : "A Level", topics: shown }];

  return (
    <div>
      <FocusPicker value={focus} onChange={choose} />
      {saveError && <p role="alert" className="mt-3 text-sm text-bad">{saveError}</p>}
      {groups.map((g) => (
        <section key={g.heading} className="mt-8">
          <h2 className="mb-3 font-serif text-xl font-semibold tracking-tight">{g.heading}</h2>
          <TopicList topics={g.topics} />
        </section>
      ))}
    </div>
  );
}
