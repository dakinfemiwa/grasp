"use client";

import Link from "next/link";
import { useState } from "react";

import { PracticeSession } from "@/components/practice/practice-session";
import { inFocus } from "@/components/topics/levels";
import { LoadState } from "@/components/topics/load-state";
import { useOverview } from "@/components/topics/use-overview";
import { Button } from "@/components/ui/button";
import { PageTitle } from "@/components/ui/heading";
import { groupByDomain } from "@/lib/curriculum";

/** Questions from several topics in a random order, without saying which topic each one is from. */
export function MixedPractice() {
  const { overview, error, retry } = useOverview();
  const [chosen, setChosen] = useState<string[]>([]);
  const [started, setStarted] = useState(false);
  if (!overview) return <LoadState error={error} retry={retry} label="Loading topics…" />;

  // Topics marked line by line use a different page, so they cannot be mixed in.
  const topics = overview.topics.filter((t) => t.kind === "model" && inFocus(t.levels, overview.level_focus));
  const toggle = (slug: string) =>
    setChosen((prev) => (prev.includes(slug) ? prev.filter((s) => s !== slug) : [...prev, slug]));

  return (
    <>
      <Link
        href="/practice"
        className="inline-block py-1 text-sm text-muted underline underline-offset-4 hover:text-ink pointer-coarse:py-3"
      >
        All topics
      </Link>
      <PageTitle className="mt-2">Mixed practice</PageTitle>
      <p className="mt-3 max-w-xl leading-7 text-muted">
        Questions from the topics you choose, without saying which topic each one is from. Working out what to do is
        part of the question, so this often feels harder than practising one topic.
      </p>
      {started ? (
        <div className="mt-8 space-y-8">
          <Button variant="outline" onClick={() => setStarted(false)}>
            Change topics
          </Button>
          <PracticeSession mix={chosen} />
        </div>
      ) : (
        <form
          className="mt-8"
          onSubmit={(e) => {
            e.preventDefault();
            setStarted(true);
          }}
        >
          <div className="space-y-8">
            {groupByDomain(topics).map((domain) => (
              <fieldset key={domain.title}>
                <legend className="font-heading text-lg font-semibold">{domain.title}</legend>
                <ul className="mt-2 divide-y divide-rule border-y border-rule">
                  {domain.topics.map((t) => (
                    <li key={t.slug}>
                      <label className="flex min-h-11 cursor-pointer items-center gap-3 py-2 hover:bg-accent-soft active:bg-accent-soft">
                        <input
                          type="checkbox"
                          className="size-4 shrink-0 accent-accent"
                          checked={chosen.includes(t.slug)}
                          onChange={() => toggle(t.slug)}
                        />
                        {t.title}
                      </label>
                    </li>
                  ))}
                </ul>
              </fieldset>
            ))}
          </div>
          <div className="mt-8 flex flex-wrap items-center gap-4">
            <Button type="submit" disabled={chosen.length < 2}>
              Start mixed practice
            </Button>
            <p role="status" className="text-sm text-muted">
              {chosen.length < 2 ? "Choose at least two topics." : `${chosen.length} topics chosen.`}
            </p>
          </div>
        </form>
      )}
    </>
  );
}
