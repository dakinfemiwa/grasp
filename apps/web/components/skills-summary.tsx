"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { describeApiError, diagnosisApi, type KnowledgeSummary } from "@/lib/api";
import { useWithToken } from "@/lib/use-practice-api";

const STATUS_TEXT: Record<KnowledgeSummary["skills"][number]["status"], string> = {
  not_enough_evidence: "Not enough to say yet",
  developing: "Developing",
  secure: "Looking secure",
};

/** Coarse labels from the written lines on /workings. Never probabilities. */
export function SkillsSummary() {
  const withToken = useWithToken();
  const [summary, setSummary] = useState<KnowledgeSummary | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    withToken(diagnosisApi.knowledge)
      .then((s) => !cancelled && setSummary(s))
      .catch((e) => !cancelled && setError(describeApiError(e)));
    return () => {
      cancelled = true;
    };
  }, [withToken]);

  const seen = summary?.skills.filter((s) => s.evidence_count > 0) ?? [];

  return (
    <section aria-labelledby="skills-heading">
      <h2 id="skills-heading" className="font-serif text-xl font-semibold tracking-tight">
        Skills
      </h2>
      {error && <p role="alert" className="mt-3 text-sm text-bad">{error}</p>}
      {!summary && !error && <p className="mt-3 text-sm text-muted">Loading…</p>}
      {summary && (
        <>
          <p className="mt-1 max-w-2xl text-sm leading-6 text-muted">{summary.note}</p>
          {!summary.enabled ? (
            <Link href="/settings" className="mt-4 inline-block text-sm text-accent underline underline-offset-4">
              Turn it on in Settings
            </Link>
          ) : seen.length === 0 ? (
            <p className="mt-4 text-sm text-muted">
              Nothing yet.{" "}
              <Link href="/workings" className="text-accent underline underline-offset-4">
                Write some working
              </Link>{" "}
              to see it here.
            </p>
          ) : (
            <ul className="mt-4 divide-y divide-rule border-y border-rule">
              {seen.map((s) => (
                <li key={s.id} className="flex flex-wrap items-baseline justify-between gap-2 py-3 text-sm">
                  <span>{s.title}</span>
                  <span className="text-muted">
                    {STATUS_TEXT[s.status]} · {s.evidence_count} {s.evidence_count === 1 ? "line" : "lines"}
                  </span>
                </li>
              ))}
            </ul>
          )}
          {summary.worth_checking.length > 0 && (
            <div className="mt-5">
              <h3 className="text-sm font-medium">Worth checking</h3>
              <ul className="mt-2 space-y-1 text-sm">
                {summary.worth_checking.map((w) => (
                  <li key={w.id}>{w.title}</li>
                ))}
              </ul>
            </div>
          )}
        </>
      )}
    </section>
  );
}
