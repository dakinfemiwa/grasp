"use client";

import { Check, Minus, X } from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";

import { Badge } from "@/components/ui/badge";
import {
  describeApiError,
  type EvidenceSummary,
  practiceApi,
  type StepOutcome,
} from "@/lib/api";
import { useWithToken } from "@/lib/use-practice-api";
import { cn } from "@/lib/utils";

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

function formatDate(iso: string) {
  return new Date(iso).toLocaleString(undefined, {
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function Status({ error, loading }: { error: string | null; loading: boolean }) {
  if (error) return <p role="alert" className="text-sm text-bad">{error}</p>;
  if (loading) return <p className="text-sm text-muted">Loading…</p>;
  return null;
}

function SectionTitle({ children }: { children: React.ReactNode }) {
  return <h2 className="font-serif text-xl font-semibold tracking-tight">{children}</h2>;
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
                {summary.objectives.map((o) => (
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
export function EvidenceOverview() {
  const { summary, error } = useEvidenceSummary();
  const withEvidence =
    summary?.objectives.filter((o) => o.correct + o.incorrect + o.missing > 0) ?? [];

  return (
    <div className="mt-14 grid gap-12 border-t border-rule pt-8 lg:grid-cols-[minmax(0,1fr)_320px]">
      <section aria-labelledby="objectives-heading">
        <h2 id="objectives-heading" className="font-serif text-xl font-semibold tracking-tight">
          Your evidence by objective
        </h2>
        <p className="mt-1 text-sm text-muted">
          Correct steps out of all marked steps. This is a count, not a mastery score.
        </p>
        <div className="mt-5">
          <Status error={error} loading={!summary} />
          {summary && withEvidence.length === 0 && (
            <p className="text-sm text-muted">No evidence yet. Answer a question to see it here.</p>
          )}
          <ul className="divide-y divide-rule">
            {withEvidence.map((o) => {
              const total = o.correct + o.incorrect + o.missing;
              return (
                <li key={o.id} className="py-3">
                  <div className="flex items-baseline justify-between gap-4 text-sm">
                    <p>
                      <span className="mr-2 font-mono text-xs text-muted">{o.id}</span>
                      {o.title}
                    </p>
                    <span className="tabular-nums text-muted">
                      {o.correct} / {total}
                    </span>
                  </div>
                  <div
                    role="meter"
                    aria-label={`${o.title}: ${o.correct} of ${total} steps correct`}
                    aria-valuemin={0}
                    aria-valuemax={total}
                    aria-valuenow={o.correct}
                    className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-sunk"
                  >
                    <div
                      className="h-full bg-accent"
                      style={{ width: `${(100 * o.correct) / total}%` }}
                    />
                  </div>
                </li>
              );
            })}
          </ul>
          {withEvidence.length > 0 && (
            <Link
              href="/progress"
              className="mt-4 inline-block text-sm text-accent underline underline-offset-4"
            >
              All objectives
            </Link>
          )}
        </div>
      </section>

      <aside className="space-y-10">
        <section aria-labelledby="totals-heading">
          <SectionTitle>
            <span id="totals-heading">Attempts</span>
          </SectionTitle>
          <Status error={null} loading={!summary && !error} />
          {summary && (
            <>
              <p className="mt-3 font-serif text-5xl font-semibold tabular-nums">
                {summary.total_attempts}
              </p>
              <p className="mt-2 text-sm leading-6 text-muted">
                Evidence for {withEvidence.length} of {summary.objectives.length} modelling
                objectives.
              </p>
            </>
          )}
        </section>

        <section aria-labelledby="recent-heading">
          <SectionTitle>
            <span id="recent-heading">Recent</span>
          </SectionTitle>
          {summary && summary.recent.length === 0 && (
            <p className="mt-3 text-sm text-muted">Nothing yet.</p>
          )}
          <ul className="mt-3 divide-y divide-rule">
            {summary?.recent.map((r) => {
              const correct = r.outcome === "correct";
              return (
                <li key={r.evidence_id} className="flex items-start gap-3 py-3">
                  {correct ? (
                    <Check aria-hidden className="mt-0.5 size-4 shrink-0 text-good" />
                  ) : r.outcome === "partial" ? (
                    <Minus aria-hidden className="mt-0.5 size-4 shrink-0 text-warn" />
                  ) : (
                    <X aria-hidden className="mt-0.5 size-4 shrink-0 text-bad" />
                  )}
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-sm font-medium">{r.template_title}</p>
                    <p className="text-xs text-muted">
                      {r.scenario_title} · {formatDate(r.created_at)}
                    </p>
                  </div>
                  <span className={cn("text-xs capitalize", correct ? "text-good" : "text-muted")}>
                    {r.outcome}
                  </span>
                </li>
              );
            })}
          </ul>
        </section>
      </aside>
    </div>
  );
}
