"use client";

import { useEffect, useState } from "react";

import { Badge } from "@/components/ui/badge";
import { SectionTitle } from "@/components/ui/heading";
import { Loading } from "@/components/ui/loading";
import { ErrorNotice } from "@/components/ui/notice";
import {
  describeApiError,
  type EvidenceSummary,
  practiceApi,
  type StepOutcome,
} from "@/lib/api";
import { useWithToken } from "@/lib/use-practice-api";

const STEP_BADGE: Record<StepOutcome, "success" | "warning" | "muted"> = {
  correct: "success",
  incorrect: "warning",
  missing: "muted",
};

function useEvidenceSummary() {
  const withToken = useWithToken();
  const [summary, setSummary] = useState<EvidenceSummary | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    let cancelled = false;
    withToken(practiceApi.evidenceSummary)
      .then((s) => !cancelled && setSummary(s))
      .catch((e) => !cancelled && setError(describeApiError(e)));
    return () => {
      cancelled = true;
    };
  }, [withToken]);
  return { summary, error };
}

function Status({ error, loading }: { error: string | null; loading: boolean }) {
  if (error) return <ErrorNotice>{error}</ErrorNotice>;
  if (loading) return <Loading label="Loading your marked steps…" />;
  return null;
}

/** Every marked step, counted against the objective it shows. */
export function EvidenceTable() {
  const { summary, error } = useEvidenceSummary();
  const seen = summary?.objectives.filter((o) => o.correct + o.incorrect + o.missing > 0) ?? [];
  return (
    <section aria-labelledby="evidence-heading">
      <SectionTitle id="evidence-heading">Marked steps</SectionTitle>
      <p className="mt-2 max-w-2xl text-sm leading-6 text-muted">
        {summary?.note ??
          "Counts of recorded evidence per objective. This is not an estimate of mastery."}{" "}
        A question assesses several objectives, and each marked step counts once for its
        objective.
      </p>
      <div className="mt-4">
        <Status error={error} loading={!summary} />
        {summary && seen.length === 0 && (
          <p className="border-t border-rule pt-4 text-sm text-muted">No marked steps yet.</p>
        )}
        {seen.length > 0 && (
          <table className="w-full text-left text-sm">
            <caption className="sr-only">Evidence by objective</caption>
            <thead className="border-b border-rule-strong text-xs text-muted">
              <tr>
                <th scope="col" className="py-2 pr-2 font-medium">Objective</th>
                <th scope="col" className="px-1.5 py-2 text-right font-medium sm:px-3">Correct</th>
                <th scope="col" className="px-1.5 py-2 text-right font-medium sm:px-3">Incorrect</th>
                <th scope="col" className="py-2 pl-1.5 text-right font-medium sm:px-3">Missing</th>
                <th scope="col" className="hidden py-2 pl-3 font-medium sm:table-cell">Last</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-rule border-b border-rule">
              {seen.map((o) => (
                <tr key={o.id}>
                  <th scope="row" className="py-3 pr-2 font-normal leading-6">{o.title}</th>
                  <td className="px-1.5 py-3 text-right tabular-nums sm:px-3">{o.correct}</td>
                  <td className="px-1.5 py-3 text-right tabular-nums sm:px-3">{o.incorrect}</td>
                  <td className="py-3 pl-1.5 text-right tabular-nums sm:px-3">{o.missing}</td>
                  <td className="hidden py-3 pl-3 sm:table-cell">
                    {o.last_outcome && <Badge variant={STEP_BADGE[o.last_outcome]}>{o.last_outcome}</Badge>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </section>
  );
}
