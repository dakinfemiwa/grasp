"use client";

import Link from "next/link";
import { useState } from "react";

import { FocusPicker } from "@/components/topics/focus-picker";
import { inFocus } from "@/components/topics/levels";
import { LoadState } from "@/components/topics/load-state";
import { TopicCatalogue } from "@/components/topics/topic-catalogue";
import { useOverview } from "@/components/topics/use-overview";
import { ErrorNotice } from "@/components/ui/notice";
import { describeApiError, type LevelFocus, settingsApi } from "@/lib/api";
import { useWithToken } from "@/lib/use-practice-api";

export function TopicMenu() {
  const withToken = useWithToken();
  const { overview, error, retry } = useOverview();
  const [chosen, setChosen] = useState<LevelFocus | null>(null);
  const [saveError, setSaveError] = useState<string | null>(null);
  if (!overview) return <LoadState error={error} retry={retry} label="Loading topics…" rows={6} />;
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

  const latest = overview.topics.find((t) => t.slug === overview.recent[0]);

  return (
    <div>
      <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-4">
        <FocusPicker value={focus} onChange={choose} />
        {latest && (
          <p className="text-sm text-muted">
            Last practised:{" "}
            <Link href={`/practice/${latest.slug}`} className="inline-block py-1 font-medium text-link pointer-coarse:py-3">
              {latest.title}
            </Link>
          </p>
        )}
      </div>
      <p className="mt-4 text-sm text-muted">
        Know a few topics already?{" "}
        <Link href="/practice/mixed" className="inline-block py-1 font-medium text-link pointer-coarse:py-3">
          Try mixed practice
        </Link>
      </p>
      {saveError && <ErrorNotice className="mt-4">{saveError}</ErrorNotice>}
      <div className="mt-10">
        <TopicCatalogue topics={overview.topics.filter((t) => inFocus(t.levels, focus))} />
      </div>
    </div>
  );
}
