"use client";

import { useEffect, useState } from "react";

import { Badge } from "@/components/ui/badge";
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
  if (error) return <p role="alert" className="text-sm text-bad">{error}</p>;
  if (loading) return <p className="text-sm text-muted">Loading…</p>;
  return null;
}

/** Full per-objective table for the progress page. */
export function EvidenceTable() {
  const { summary, error } = useEvidenceSummary();
  return (
    <section>
      <p className="max-w-2xl text-sm leading-6 text-muted">
        {summary?.note ??
          "Counts of recorded evidence per objective. This is not an estimate of mastery."}{" "}
        A question assesses several objectives, and each marked step counts once for its
        objective.
      </p>
      <div className="mt-6">
        <Status error={error} loading={!summary} />
        {summary && (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[560px] text-left text-sm">
              <caption className="sr-only">Evidence by objective</caption>
              <thead className="border-b border-rule-strong text-xs text-muted">
                <tr>
                  <th scope="col" className="py-2 pr-4 font-medium">Objective</th>
                  <th scope="col" className="py-2 pr-4 text-right font-medium">Correct</th>
                  <th scope="col" className="py-2 pr-4 text-right font-medium">Incorrect</th>
                  <th scope="col" className="py-2 pr-4 text-right font-medium">Missing</th>
                  <th scope="col" className="py-2 font-medium">Last</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-rule">
                {summary.objectives.filter((o) => o.correct + o.incorrect + o.missing > 0).map((o) => (
                  <tr key={o.id}>
                    <td className="py-3 pr-4">
                      <span className="mr-2 font-mono text-xs text-muted">{o.id}</span>
                      {o.title}
                    </td>
                    <td className="py-3 pr-4 text-right tabular-nums">{o.correct}</td>
                    <td className="py-3 pr-4 text-right tabular-nums">{o.incorrect}</td>
                    <td className="py-3 pr-4 text-right tabular-nums">{o.missing}</td>
                    <td className="py-3">
                      {o.last_outcome ? (
                        <Badge variant={STEP_BADGE[o.last_outcome]}>{o.last_outcome}</Badge>
                      ) : (
                        <span className="text-muted">No evidence yet</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </section>
  );
}

/** Dashboard: objectives with evidence on the left; totals and recent attempts on the right. */
