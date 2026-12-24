"use client";

import { Check, Clock, Loader2, Minus, Shuffle, X } from "lucide-react";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { useEffect, useRef, useState } from "react";

import { equalsPosition, Expression, MathText } from "@/components/maths/notation";
import { SymbolBar } from "@/components/maths/symbol-bar";
import { HintNote, QuestionText } from "@/components/practice/question";
import { Button } from "@/components/ui/button";
import { fieldClass } from "@/components/ui/field";
import { SectionTitle, SubsectionTitle } from "@/components/ui/heading";
import { Loading } from "@/components/ui/loading";
import { ErrorNotice } from "@/components/ui/notice";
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

/** The API ends a parse error with its code, "[unknown_name]". submit() needs it; students don't. */
const withoutCode = (message: string) => message.replace(/\s*\[[a-z_]+\]$/, "");

function newStepId() {
  return `s-${crypto.randomUUID()}`;
}

/** The tick, cross or query a teacher would put beside the line. */
function StatusMark({ step }: { step: WorkingsStep }) {
  const s = step.verification_status;
  const drifted = s === "VERIFIED" && step.consistent_with_original === "no";
  const className = "size-4 shrink-0";
  if (s === "EXECUTION_ERROR" || s === "TIMEOUT") return <Clock aria-hidden className={cn(className, "text-warn")} />;
  if (s === "UNVERIFIED") return <Minus aria-hidden className={cn(className, "text-muted")} />;
  if (s === "DISPROVED") return <X aria-hidden strokeWidth={2.5} className={cn(className, "text-bad")} />;
  return <Check aria-hidden strokeWidth={2.5} className={cn(className, drifted ? "text-warn" : "text-good")} />;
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
  return <span className={cn("font-medium", tone)}>{text}</span>;
}

function ResultPanel({ result, headingRef }: { result: WorkingsResult; headingRef: React.Ref<HTMLHeadingElement> }) {
  const headline =
    result.correctness === "correct"
      ? "You reached the solution."
      : result.correctness === "unresolved"
        ? "Some lines couldn’t be checked, so this is not final."
        : "You did not reach a checked solution this time.";
  return (
    <section aria-labelledby="result-heading" className="pt-4">
      <div className="flex items-baseline justify-between gap-4">
        <SectionTitle id="result-heading" ref={headingRef} tabIndex={-1} className="scroll-mt-8 outline-none">
          Result
        </SectionTitle>
        <p className="font-heading text-xl font-semibold tabular-nums">
          {result.marks_awarded} / {result.marks_available}
          <span className="ml-1.5 font-sans text-sm font-normal text-muted">marks</span>
        </p>
      </div>
      <p className="mt-1 leading-7">{headline}</p>
      <ul className="mt-5 divide-y divide-rule border-y border-rule text-sm">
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
              <p className="leading-6">
                {c.description}{" "}
                <span className="font-medium">
                  {c.state === "awarded" ? "Awarded" : c.state === "pending" ? "Pending" : "Not shown"}
                </span>
              </p>
              {c.state === "awarded" && c.evidence_steps.length > 0 && (
                <p className="mt-0.5 text-xs leading-5 text-muted">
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
      <p className="mt-4 text-sm leading-6 text-muted">{result.note}</p>
    </section>
  );
}

function HelpPanel({ help, busy, onPractise }: { help: WorkingsHelp; busy: boolean; onPractise: () => void }) {
  return (
    <aside aria-label="Hint">
      <HintNote>
        <p>
          <MathText>{help.hint}</MathText>
        </p>
        <p className="mt-3 font-medium">An example</p>
        <ol className="text-base leading-7">
          {help.worked_example.map((line) => (
            <li key={line}>
              <Expression source={line} equalsAt={equalsPosition(help.worked_example)} />
            </li>
          ))}
        </ol>
        <dl className="mt-3 grid grid-cols-[auto_minmax(0,1fr)] gap-x-3">
          <dt className="font-medium text-good">Works</dt>
          <dd className="text-base">
            <Expression source={help.contrast.valid} />
          </dd>
          <dt className="font-medium text-bad">Doesn’t</dt>
          <dd className="text-base">
            <Expression source={help.contrast.invalid} />
          </dd>
        </dl>
        <p className="mt-1">
          <MathText>{help.contrast.why}</MathText>
        </p>
        <Button type="button" variant="outline" size="sm" className="mt-3" onClick={onPractise} disabled={busy}>
          Try a new one on your own
        </Button>
      </HintNote>
    </aside>
  );
}

export function WorkingsSession({ families }: { families: string[] }) {
  const withToken = useWithToken();
  const router = useRouter();
  const pathname = usePathname();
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
  const resultRef = useRef<HTMLHeadingElement>(null);
  const [justFinished, setJustFinished] = useState(false);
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

  // Take the student to their marks when they finish, but not when reopening old work.
  useEffect(() => {
    if (justFinished) resultRef.current?.focus();
  }, [justFinished]);

  async function start(familyId?: string) {
    setBusy(true);
    setError(null);
    try {
      const a = await withToken(workingsApi.start, familyId ? { family_id: familyId } : {});
      setAttempt(a);
      setJustFinished(false);
      router.replace(`${pathname}?attempt=${a.id}`);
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
      setJustFinished(false);
      router.replace(`${pathname}?attempt=${a.id}`);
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
      setJustFinished(true);
    } catch (e) {
      setError(describeApiError(e));
    } finally {
      setBusy(false);
    }
  }

  if (attemptParam && loading && !attempt) return <Loading label="Loading your working…" />;

  if (!attempt) {
    return (
      <>
        {error && <ErrorNotice className="mb-4">{error}</ErrorNotice>}
        <p className="mb-5 max-w-xl text-sm leading-6 text-muted">
          Write your solution one line at a time, as you would on paper. Each line is checked as you go.
        </p>
        <div className="flex flex-wrap gap-3">
          <Button onClick={() => start(families[Math.floor(Math.random() * families.length)])} disabled={busy}>
            {busy ? <Loader2 aria-hidden className="size-4 animate-spin" /> : <Shuffle aria-hidden className="size-4" />}
            Start a question
          </Button>
          {adaptive && (
            <Button variant="outline" onClick={startRecommended} disabled={busy}>
              Practise something next
            </Button>
          )}
        </div>
      </>
    );
  }

  const finished = attempt.status === "finished";
  const last = attempt.steps[attempt.steps.length - 1];
  const equalsAt = equalsPosition([attempt.start_equation, ...attempt.steps.map((s) => s.expression)]);
  const row = "grid grid-cols-[1.5rem_minmax(0,1fr)] gap-x-2";
  const margin = "font-heading leading-7 text-muted";

  return (
    <div className="space-y-8">
      <section aria-labelledby="question-heading" className="space-y-6">
        <QuestionText>{attempt.prompt}</QuestionText>
          {help && <HelpPanel help={help} busy={busy} onPractise={() => start(help.transfer_family)} />}
          {!finished && !help && attempt.help_available && (
            <HintNote>
              <p>
                Something has come up in more than one of your questions. A short hint is available. Lines you
                write after it won’t count towards your skills summary.
              </p>
              <Button className="mt-2" type="button" size="sm" variant="outline" onClick={showHelp} disabled={busy}>
                Show the hint
              </Button>
            </HintNote>
          )}
      </section>

      <section aria-labelledby="working-heading">
        <SubsectionTitle as="h2" id="working-heading">
          Your working
        </SubsectionTitle>
        <ol aria-label="Your lines" className="mt-3 divide-y divide-rule border-y border-rule">
          <li className={cn(row, "py-3")}>
            <span className="col-start-2 flex items-baseline justify-between gap-3 text-lg leading-7">
              <Expression source={attempt.start_equation} equalsAt={equalsAt} />
              <span className="font-sans text-xs text-muted">Question</span>
            </span>
          </li>
          {attempt.steps.map((s) => (
            <li key={s.client_step_id} className={cn(row, "py-3")}>
              <span className={margin}>{s.sequence}.</span>
              <div className="min-w-0">
                <p className="flex items-start justify-between gap-3 text-lg leading-7">
                  <Expression source={s.expression} equalsAt={equalsAt} className="min-w-0" />
                  <span className="pt-1.5">
                    <StatusMark step={s} />
                  </span>
                </p>
                <p className="mt-0.5 text-sm leading-6">
                  <StatusWord step={s} expand={attempt.kind === "expand"} />
                  <span className="text-muted">
                    {" "}· <MathText>{s.mathematical_feedback}</MathText>
                  </span>
                </p>
                {s.claimed_reason && <p className="text-xs leading-5 text-muted">You said: {s.claimed_reason}</p>}
                {s.candidate_operations.length > 0 && (
                  <p className="text-xs leading-5 text-muted">
                    {s.interpretation_status === "ambiguous" ? "Could be: " : "Looks like: "}
                    {s.candidate_operations.map((c) => c.label).join(" or ")}
                  </p>
                )}
              </div>
            </li>
          ))}
        </ol>

        {!finished && (
          <form onSubmit={submit} className="mt-6">
            <div className="space-y-5">
              <div className="space-y-1.5">
                <div className="flex items-baseline justify-between gap-4 text-sm">
                  <label htmlFor="line" className="shrink-0 font-medium">
                    Line {attempt.steps.length + 1}
                  </label>
                  {/* Beside the label, so nothing moves when typing starts. */}
                  {line.trim() && (
                    <span aria-hidden className="min-w-0 truncate text-muted">
                      Reads as <Expression source={line} className="text-ink" />
                    </span>
                  )}
                </div>
                <p id="line-help" className="text-sm leading-6 text-muted">
                  Write what comes next, e.g. <Expression source={attempt.kind === "expand" ? "3x + 6" : "x + 2 = 7"} />
                </p>
                <input
                  id="line"
                  ref={inputRef}
                  className={fieldClass}
                  value={line}
                  onChange={(e) => setLine(e.target.value)}
                  aria-describedby={error ? "line-help line-error" : "line-help"}
                  autoComplete="off"
                  autoCapitalize="none"
                  spellCheck={false}
                  maxLength={120}
                  // Read-only, not disabled: a disabled input would lose the keyboard focus after every line.
                  readOnly={busy}
                  autoFocus
                />
                <SymbolBar kind={attempt.kind === "expand" ? "expression" : "equation"} disabled={busy} getInput={() => inputRef.current} onInsert={setLine} />
              </div>

              {error && (
                <div id="line-error">
                  <ErrorNotice>{withoutCode(error)}</ErrorNotice>
                </div>
              )}

              <div className="flex flex-wrap gap-3">
                <Button type="submit" disabled={busy || !line.trim()}>
                  {busy && <Loader2 aria-hidden className="size-4 animate-spin" />}
                  Check this line
                </Button>
                <Button type="button" variant="outline" onClick={finish} disabled={busy}>
                  I’m finished
                </Button>
              </div>

              <fieldset className="border-t border-rule pt-5">
                <legend className="sr-only">What you did in this line (optional)</legend>
                <p aria-hidden className="mb-3 text-sm text-muted">
                  What did you do? (optional)
                </p>
                <div className="flex flex-wrap gap-3">
                  <div className="min-w-40 flex-1">
                    <label htmlFor="operation" className="mb-1.5 block text-sm font-medium">
                      Operation
                    </label>
                    <select
                      id="operation"
                      className={fieldClass}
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
                    <div className="w-20">
                      <label htmlFor="amount" className="mb-1.5 block text-sm font-medium">
                        By
                      </label>
                      <input
                        id="amount"
                        className={fieldClass}
                        value={amount}
                        onChange={(e) => setAmount(e.target.value)}
                        autoComplete="off"
                        maxLength={20}
                        disabled={busy}
                      />
                    </div>
                  )}
                  <div className="min-w-48 flex-1">
                    <label htmlFor="reason" className="mb-1.5 block text-sm font-medium">
                      Or say it in your own words
                    </label>
                    <input
                      id="reason"
                      className={fieldClass}
                      value={reason}
                      onChange={(e) => setReason(e.target.value)}
                      placeholder="e.g. divide both sides by 3"
                      autoComplete="off"
                      maxLength={200}
                      disabled={busy}
                    />
                  </div>
                </div>
              </fieldset>
            </div>
          </form>
        )}
      </section>

      <div aria-live="polite" className="sr-only">
        {last ? `Line ${last.sequence}: ${last.mathematical_feedback}` : ""}
      </div>

      {finished && error && <ErrorNotice>{error}</ErrorNotice>}
      {finished && attempt.result && <ResultPanel result={attempt.result} headingRef={resultRef} />}
      {finished && (
        <Button onClick={() => router.push(pathname)}>
          <Shuffle aria-hidden className="size-4" /> Try another question
        </Button>
      )}
    </div>
  );
}
