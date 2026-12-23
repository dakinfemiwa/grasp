"use client";

import { Check, Clock, Loader2, Minus, X } from "lucide-react";
import { useRouter, useSearchParams } from "next/navigation";
import { useEffect, useRef, useState } from "react";

import { Button } from "@/components/ui/button";
import {
  describeApiError,
  diagnosisApi,
  OPERATIONS,
  settingsApi,
  type OperationId,
  type WorkingsAttempt,
  type WorkingsHelp,
  type WorkingsResult,
  type WorkingsStep,
  workingsApi,
} from "@/lib/api";
import { useWithToken } from "@/lib/use-practice-api";
import { cn } from "@/lib/utils";

const inputClass =
  "h-11 w-full rounded-md border border-rule-strong bg-surface px-3 font-mono text-base text-ink placeholder:text-muted/70 disabled:opacity-60";

function newStepId() {
  return `s-${crypto.randomUUID()}`;
}

function StatusMark({ step }: { step: WorkingsStep }) {
  const s = step.verification_status;
  if (s === "EXECUTION_ERROR" || s === "TIMEOUT")
    return <Clock aria-hidden className="mt-1 size-4 shrink-0 text-warn" />;
  if (s === "UNVERIFIED") return <Minus aria-hidden className="mt-1 size-4 shrink-0 text-muted" />;
  if (s === "DISPROVED") return <X aria-hidden className="mt-1 size-4 shrink-0 text-bad" />;
  return <Check aria-hidden className="mt-1 size-4 shrink-0 text-good" />;
}

function StatusWord({ step, expand }: { step: WorkingsStep; expand: boolean }) {
  const s = step.verification_status;
  const [text, tone] =
    s === "VERIFIED" && step.consistent_with_original === "no"
      ? ["Follows from your last line, but has drifted from the question", "text-warn"]
      : s === "VERIFIED"
        ? ["Checked", "text-good"]
        : s === "DISPROVED"
          ? [expand ? "Changes the value" : "Changes the solutions", "text-bad"]
          : s === "UNVERIFIED"
            ? ["Can’t be checked automatically", "text-muted"]
            : ["Checker unavailable", "text-warn"];
  return <span className={cn("text-xs font-medium", tone)}>{text}</span>;
}

function ResultPanel({ result }: { result: WorkingsResult }) {
  const headline =
    result.correctness === "correct"
      ? "You reached the solution."
      : result.correctness === "unresolved"
        ? "Some lines couldn’t be checked, so this is not final."
        : "You did not reach a checked solution this time.";
  return (
    <section aria-labelledby="result-heading" className="mt-10 border-t border-rule pt-8">
      <div className="flex items-baseline justify-between gap-4">
        <h2 id="result-heading" className="font-serif text-xl font-semibold tracking-tight">
          Result
        </h2>
        <p className="font-serif text-2xl tabular-nums">
          {result.marks_awarded} / {result.marks_available}
          <span className="ml-1 text-sm text-muted">marks</span>
        </p>
      </div>
      <p className="mt-2 leading-7">{headline}</p>
      <ul className="mt-5 divide-y divide-rule border-y border-rule">
        {result.criteria.map((c) => (
          <li key={c.id} className="flex gap-3 py-3">
            {c.state === "awarded" ? (
              <Check aria-hidden className="mt-0.5 size-4 shrink-0 text-good" />
            ) : c.state === "pending" ? (
              <Clock aria-hidden className="mt-0.5 size-4 shrink-0 text-warn" />
            ) : (
              <X aria-hidden className="mt-0.5 size-4 shrink-0 text-bad" />
            )}
            <div>
              <p className="text-sm">
                {c.description}{" "}
                <span className="font-medium">
                  {c.state === "awarded" ? "Awarded" : c.state === "pending" ? "Pending" : "Not shown"}
                </span>
              </p>
              {c.state === "awarded" && c.evidence_steps.length > 0 && (
                <p className="mt-0.5 text-xs text-muted">
                  From line {c.evidence_steps.join(", ")}. {c.basis}
                </p>
              )}
            </div>
          </li>
        ))}
      </ul>
      {result.locally_valid_after_error.length > 0 && (
        <p className="mt-4 text-sm leading-6 text-muted">
          Line {result.locally_valid_after_error.join(", ")} followed correctly from the line before
          but not from the original question, so they earn no marks.
        </p>
      )}
      {result.claimed_method_mismatches.length > 0 && (
        <p className="mt-2 text-sm leading-6 text-muted">
          On line {result.claimed_method_mismatches.join(", ")} the operation you described
          didn’t match what your line did. This doesn’t change your marks.
        </p>
      )}
      {result.strategy_notes.map((n) => (
        <p key={n} className="mt-2 text-sm leading-6">
          {n}
        </p>
      ))}
      <p className="mt-4 text-xs leading-5 text-muted">{result.note}</p>
    </section>
  );
}

function HelpPanel({ help, busy, onPractise }: { help: WorkingsHelp; busy: boolean; onPractise: () => void }) {
  return (
    <aside aria-label="Hint" className="mt-6 space-y-3 rounded-md border border-rule-strong bg-surface px-4 py-4 text-sm leading-6">
      <p>{help.hint}</p>
      <div>
        <p className="font-medium">An example</p>
        <ol className="font-mono">
          {help.worked_example.map((line) => (
            <li key={line}>{line}</li>
          ))}
        </ol>
      </div>
      <p>
        <span className="font-medium text-good">Works:</span> <span className="font-mono">{help.contrast.valid}</span>
        <br />
        <span className="font-medium text-bad">Doesn’t:</span> <span className="font-mono">{help.contrast.invalid}</span>
        <br />
        <span className="text-muted">{help.contrast.why}</span>
      </p>
      <Button type="button" variant="outline" onClick={onPractise} disabled={busy}>
        Try a new one on your own
      </Button>
    </aside>
  );
}

export function WorkingsSession() {
  const withToken = useWithToken();
  const router = useRouter();
  const params = useSearchParams();
  const attemptParam = Number(params.get("attempt")) || null;

  const [stored, setAttempt] = useState<WorkingsAttempt | null>(null);
  // The URL decides what is shown, so "try another" (no ?attempt) returns to the start screen.
  const attempt = attemptParam && stored?.id === attemptParam ? stored : null;
  const [loading, setLoading] = useState(Boolean(attemptParam));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [line, setLine] = useState("");
  const [reason, setReason] = useState("");
  const [operation, setOperation] = useState<OperationId | "">("");
  const [amount, setAmount] = useState("");
  const [helpFor, setHelpFor] = useState<{ attemptId: number; help: WorkingsHelp } | null>(null);
  // One id per logical submit: a retry after a network failure reuses it, so no duplicate line is stored.
  const pendingId = useRef<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  // Recommendations need the adaptive opt-in. If this can't be read, the button stays hidden.
  const [adaptive, setAdaptive] = useState(false);

  useEffect(() => {
    let cancelled = false;
    withToken(settingsApi.get)
      .then((s) => !cancelled && setAdaptive(s.adaptive_enabled))
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [withToken]);

  useEffect(() => {
    if (!attemptParam) return;
    let cancelled = false;
    withToken(workingsApi.get, attemptParam)
      .then((a) => !cancelled && setAttempt(a))
      .catch((e) => !cancelled && setError(describeApiError(e)))
      .finally(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
  }, [attemptParam, withToken]);

  async function start(familyId?: string) {
    setBusy(true);
    setError(null);
    try {
      const a = await withToken(workingsApi.start, familyId ? { family_id: familyId } : {});
      setAttempt(a);
      router.replace(`/workings?attempt=${a.id}`);
    } catch (e) {
      setError(describeApiError(e));
    } finally {
      setBusy(false);
    }
  }

  async function startRecommended() {
    setBusy(true);
    setError(null);
    try {
      const next = await withToken(diagnosisApi.next);
      const a = await withToken(workingsApi.start, { family_id: next.family_id, seed: next.seed });
      setAttempt(a);
      router.replace(`/workings?attempt=${a.id}`);
    } catch (e) {
      setError(describeApiError(e));
    } finally {
      setBusy(false);
    }
  }

  const help = attempt && helpFor?.attemptId === attempt.id ? helpFor.help : null;

  async function showHelp() {
    if (!attempt) return;
    setBusy(true);
    setError(null);
    try {
      setHelpFor({ attemptId: attempt.id, help: await withToken(workingsApi.help, attempt.id) });
    } catch (e) {
      setError(describeApiError(e));
    } finally {
      setBusy(false);
    }
  }

  // An expression has no "both sides".
  const operations = OPERATIONS.filter((o) => attempt?.kind !== "expand" || !o.number);
  const takesNumber = operations.some((o) => o.id === operation && o.number);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (!attempt || !line.trim()) return;
    setBusy(true);
    setError(null);
    pendingId.current ??= newStepId();
    try {
      const step = await withToken(workingsApi.submitStep, attempt.id, {
        client_step_id: pendingId.current,
        sequence: attempt.steps.length + 1,
        expression: line.trim(),
        claimed_reason: reason.trim() || undefined,
        claimed_operation: operation
          ? { rule_id: operation, argument: takesNumber ? amount.trim() || undefined : undefined }
          : undefined,
      });
      pendingId.current = null;
      setAttempt({ ...attempt, steps: [...attempt.steps, step], help_available: step.help_available });
      setLine("");
      setReason("");
      setOperation("");
      setAmount("");
      inputRef.current?.focus();
    } catch (err) {
      // Unreadable input is not stored: let the student fix it and send a new line.
      const msg = describeApiError(err);
      if (/\[[a-z_]+\]$/.test(msg) || msg.includes("422")) pendingId.current = null;
      setError(msg);
    } finally {
      setBusy(false);
    }
  }

  async function finish() {
    if (!attempt) return;
    setBusy(true);
    setError(null);
    try {
      const result = await withToken(workingsApi.finish, attempt.id);
      setAttempt({ ...attempt, status: "finished", result });
    } catch (e) {
      setError(describeApiError(e));
    } finally {
      setBusy(false);
    }
  }

  if (attemptParam && loading && !attempt) return <p className="text-sm text-muted">Loading your working…</p>;

  if (!attempt) {
    return (
      <div>
        {error && (
          <p role="alert" className="mb-4 rounded-md border border-bad/30 bg-bad-soft px-4 py-3 text-sm text-bad">
            {error}
          </p>
        )}
        <div className="flex flex-wrap gap-3">
          <Button onClick={() => start()} disabled={busy}>
            {busy && <Loader2 className="size-4 animate-spin" />}
            Start a question
          </Button>
          <Button variant="outline" onClick={() => start("ALG-EXPAND-LINEAR")} disabled={busy}>
            Practise expanding
          </Button>
          {adaptive && (
            <Button variant="outline" onClick={startRecommended} disabled={busy}>
              Practise something next
            </Button>
          )}
        </div>
      </div>
    );
  }

  const finished = attempt.status === "finished";
  const last = attempt.steps[attempt.steps.length - 1];

  return (
    <div>
      <p className="font-serif text-2xl leading-9">{attempt.prompt}</p>

      <ol className="mt-8 divide-y divide-rule border-y border-rule" aria-label="Your lines">
        <li className="flex gap-3 py-3 text-muted">
          <span className="w-6 shrink-0 text-right font-serif">0.</span>
          <span className="font-mono">{attempt.start_equation}</span>
          <span className="ml-auto text-xs">Question</span>
        </li>
        {attempt.steps.map((s) => (
          <li key={s.client_step_id} className="py-3">
            <div className="flex gap-3">
              <span className="w-6 shrink-0 text-right font-serif text-muted">{s.sequence}.</span>
              <StatusMark step={s} />
              <div className="min-w-0 flex-1">
                <p className="font-mono text-base">{s.expression}</p>
                {s.claimed_reason && (
                  <p className="text-xs text-muted">You said: {s.claimed_reason}</p>
                )}
                <p className="mt-1 text-sm leading-6">
                  <StatusWord step={s} expand={attempt.kind === "expand"} />
                  <span className="text-muted"> · {s.mathematical_feedback}</span>
                </p>
                {s.candidate_operations.length > 0 && (
                  <p className="mt-0.5 text-xs text-muted">
                    {s.interpretation_status === "ambiguous" ? "Could be: " : "Looks like: "}
                    {s.candidate_operations.map((c) => c.label).join(" or ")}
                  </p>
                )}
              </div>
            </div>
          </li>
        ))}
      </ol>

      <div aria-live="polite" className="sr-only">
        {last ? `Line ${last.sequence}: ${last.mathematical_feedback}` : ""}
      </div>

      {error && (
        <p role="alert" className="mt-4 rounded-md border border-bad/30 bg-bad-soft px-4 py-3 text-sm text-bad">
          {error}
        </p>
      )}

      {help && <HelpPanel help={help} busy={busy} onPractise={() => start(help.transfer_family)} />}
      {!finished && !help && attempt.help_available && (
        <div className="mt-6 rounded-md border border-rule-strong bg-surface px-4 py-3">
          <p className="text-sm">
            Something has come up in more than one of your questions. A short hint is available. Lines you
            write after it won’t count towards your skills summary.
          </p>
          <Button className="mt-3" type="button" variant="outline" onClick={showHelp} disabled={busy}>
            Show the hint
          </Button>
        </div>
      )}

      {!finished && (
        <form onSubmit={submit} className="mt-6 space-y-4">
          <div>
            <label htmlFor="line" className="mb-1.5 block text-sm font-medium">
              Line {attempt.steps.length + 1}
            </label>
            <input
              id="line"
              ref={inputRef}
              className={inputClass}
              value={line}
              onChange={(e) => setLine(e.target.value)}
              placeholder={attempt.kind === "expand" ? "e.g. 3x + 6" : "e.g. x + 2 = 7"}
              autoComplete="off"
              spellCheck={false}
              maxLength={120}
              disabled={busy}
              autoFocus
            />
          </div>
          <div className="flex flex-wrap gap-3">
            <div className="min-w-56 flex-1">
              <label htmlFor="operation" className="mb-1.5 block text-sm font-medium">
                Operation <span className="font-normal text-muted">(optional)</span>
              </label>
              <select
                id="operation"
                className={cn(inputClass, "font-sans text-sm")}
                value={operation}
                onChange={(e) => setOperation(e.target.value as OperationId | "")}
                disabled={busy}
              >
                <option value="">Not saying</option>
                {operations.map((o) => (
                  <option key={o.id} value={o.id}>
                    {o.label}
                  </option>
                ))}
              </select>
            </div>
            {takesNumber && (
              <div className="w-28">
                <label htmlFor="amount" className="mb-1.5 block text-sm font-medium">
                  By
                </label>
                <input
                  id="amount"
                  className={inputClass}
                  value={amount}
                  onChange={(e) => setAmount(e.target.value)}
                  autoComplete="off"
                  maxLength={20}
                  disabled={busy}
                />
              </div>
            )}
          </div>
          <div>
            <label htmlFor="reason" className="mb-1.5 block text-sm font-medium">
              Or say it in your own words <span className="font-normal text-muted">(optional)</span>
            </label>
            <input
              id="reason"
              className={cn(inputClass, "font-sans text-sm")}
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              placeholder="e.g. divide both sides by 3"
              autoComplete="off"
              maxLength={200}
              disabled={busy}
            />
          </div>
          <div className="flex flex-wrap gap-3">
            <Button type="submit" disabled={busy || !line.trim()}>
              {busy && <Loader2 className="size-4 animate-spin" />}
              Check this line
            </Button>
            <Button type="button" variant="outline" onClick={finish} disabled={busy}>
              I’m finished
            </Button>
          </div>
        </form>
      )}

      {finished && attempt.result && <ResultPanel result={attempt.result} />}
      {finished && (
        <Button className="mt-6" variant="outline" onClick={() => router.push("/workings")}>
          Try another question
        </Button>
      )}
    </div>
  );
}
