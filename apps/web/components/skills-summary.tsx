"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { SectionTitle } from "@/components/ui/heading";
import { Loading } from "@/components/ui/loading";
import { ErrorNotice } from "@/components/ui/notice";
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
      <SectionTitle id="skills-heading">Skills</SectionTitle>
      {error && <ErrorNotice className="mt-3">{error}</ErrorNotice>}
      {!summary && !error && <Loading label="Loading your skills…" />}
      {summary && (
        <>
          <p className="mt-2 max-w-2xl text-sm leading-6 text-muted">{summary.note}</p>
          {!summary.enabled ? (
            <Link href="/settings" className="mt-3 inline-block py-1 text-sm text-link">
              Turn it on in Settings
            </Link>
          ) : seen.length === 0 ? (
            <p className="mt-4 text-sm text-muted">
              Nothing yet.{" "}
              <Link href="/practice" className="text-link">
                Write some working
              </Link>{" "}
              to see it here.
            </p>
          ) : (
            <ul className="mt-4 divide-y divide-rule border-y border-rule text-sm">
              {seen.map((s) => (
                <li key={s.id} className="flex flex-wrap items-baseline justify-between gap-x-4 py-3">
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
              <h3 className="font-heading font-medium">Worth checking</h3>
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
