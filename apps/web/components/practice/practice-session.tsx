"use client";

import {
  CheckCircle2,
  CircleDashed,
  Lightbulb,
  Loader2,
  RefreshCw,
  Shuffle,
  XCircle,
} from "lucide-react";
import { useEffect, useRef, useState } from "react";

import { QuestionGraphs } from "@/components/maths/graph";
import { Expression, MathText } from "@/components/maths/notation";
import { SymbolBar } from "@/components/maths/symbol-bar";
import { HintNote, QuestionText } from "@/components/practice/question";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { fieldClass, lockedFieldClass } from "@/components/ui/field";
import { SectionTitle, SubsectionTitle } from "@/components/ui/heading";
import { ErrorNotice } from "@/components/ui/notice";
import {
  type AttemptResult,
  describeApiError,
  type Objective,
  practiceApi,
  type QuestionInstance,
  type ResponseField,
  type StepOutcome,
  type StructuredResponse,
} from "@/lib/api";
import { useWithToken } from "@/lib/use-practice-api";
import { cn } from "@/lib/utils";

const OUTCOME_BADGE = {
  correct: "success",
  partial: "warning",
  incorrect: "danger",
  missing: "muted",
} as const;

const OUTCOME_TEXT: Record<StepOutcome, string> = {
  correct: "text-good",
  incorrect: "text-bad",
  missing: "text-muted",
};

function OutcomeIcon({ outcome }: { outcome: StepOutcome }) {
  if (outcome === "correct")
    return <CheckCircle2 aria-hidden className="mt-0.5 size-4 shrink-0 text-good" />;
  if (outcome === "incorrect")
    return <XCircle aria-hidden className="mt-0.5 size-4 shrink-0 text-bad" />;
  return <CircleDashed aria-hidden className="mt-0.5 size-4 shrink-0 text-muted" />;
}

/** Turns the raw input strings into the typed structured response. Problems are keyed by field name. */
function buildResponse(
  fields: ResponseField[],
  values: Record<string, string>,
): { response: StructuredResponse; problems: Record<string, string> } {
  const response: StructuredResponse = {};
  const problems: Record<string, string> = {};
  for (const field of fields) {
    // A minus copied from the typeset question is not a hyphen, and Number() only reads hyphens.
    const raw = (values[field.name] ?? "").trim().replace(/\u2212/g, "-");
    if (!raw) continue;
    if (field.kind === "number") {
      const n = Number(raw);
      if (Number.isFinite(n)) response[field.name] = n;
      else problems[field.name] = "Enter a number, such as 4.5 or -3.";
    } else if (field.kind === "number_list") {
      const parts = raw.split(/[\s,;]+/).filter(Boolean).map(Number);
      if (parts.every(Number.isFinite)) response[field.name] = parts;
      else problems[field.name] = "Enter numbers separated by commas, such as 2, -5.";
    } else {
      response[field.name] = raw;
    }
  }
  return { response, problems };
}

const fieldId = (name: string) => `field-${name}`;
const isMaths = (field: ResponseField) => field.kind === "expression" || field.kind === "equation";

function ChoiceInput({
  field,
  value,
  locked,
  onChange,
}: {
  field: ResponseField;
  value: string;
  locked: boolean;
  onChange: (value: string) => void;
}) {
  const id = fieldId(field.name);
  return (
    <fieldset aria-describedby={field.help ? `${id}-help` : undefined}>
      <legend className="text-sm font-medium">
        <MathText>{field.label}</MathText>
      </legend>
      {field.help && (
        <p id={`${id}-help`} className="text-sm leading-6 text-muted">
          <MathText>{field.help}</MathText>
        </p>
      )}
      <div className="mt-1.5 flex flex-wrap gap-2">
        {field.options.map((option) => {
          const chosen = value === option;
          return (
            <label
              key={option}
              className={cn(
                "flex min-h-10 items-center gap-2.5 rounded-md border px-3 py-2 text-sm pointer-coarse:min-h-11 transition-colors has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-offset-2 has-[:focus-visible]:outline-accent",
                chosen ? "border-accent bg-accent-soft font-medium text-accent-strong" : "border-rule-strong bg-surface",
                locked ? !chosen && "text-muted" : "cursor-pointer hover:border-accent hover:bg-accent-soft active:bg-accent-soft",
              )}
            >
              <input
                type="radio"
                name={id}
                className="size-4 shrink-0 accent-accent"
                checked={chosen}
                disabled={locked}
                onChange={() => onChange(option)}
                // Choosing the same answer again clears it, so a part can be left blank.
                onClick={() => chosen && onChange("")}
              />
              {option}
            </label>
          );
        })}
      </div>
    </fieldset>
  );
}

function TextInput({
  field,
  value,
  problem,
  locked,
  onChange,
  onFocus,
}: {
  field: ResponseField;
  value: string;
  problem?: string;
  locked: boolean;
  onChange: (value: string) => void;
  onFocus: () => void;
}) {
  const id = fieldId(field.name);
  const described = [field.help && !locked && `${id}-help`, problem && `${id}-problem`].filter(Boolean).join(" ");
  return (
    // Two shared rows, so inputs side by side stay level whatever is above or below them.
    <div className="row-span-2 grid min-w-0 grid-rows-subgrid gap-y-1.5">
      <div className="self-end text-sm">
        <div className="flex flex-wrap items-baseline justify-between gap-x-4">
          <label htmlFor={id} className="font-medium">
            <MathText>{field.label}</MathText>
            {field.unit && <span className="font-normal text-muted"> ({field.unit})</span>}
          </label>
          {/* Beside the label when there is room, so the field stays put when typing starts. */}
          {isMaths(field) && !locked && value.trim() && (
            <span aria-hidden className="max-w-full truncate text-muted">
              Reads as <Expression source={value} className="text-ink" />
            </span>
          )}
        </div>
        {field.help && !locked && (
          <p id={`${id}-help`} className="leading-6 text-muted">
            <MathText>{field.help}</MathText>
          </p>
        )}
      </div>
      <div>
        <input
          id={id}
          className={cn(fieldClass, "scroll-mt-28", locked && lockedFieldClass)}
          value={value}
          readOnly={locked}
          inputMode={field.kind === "number" ? "decimal" : undefined}
          aria-describedby={described || undefined}
          aria-invalid={problem ? true : undefined}
          autoComplete="off"
          autoCapitalize="none"
          spellCheck={false}
          onChange={(e) => onChange(e.target.value)}
          onFocus={onFocus}
        />
        {problem && (
          <p id={`${id}-problem`} className="mt-1.5 text-sm text-bad">
            {problem}
          </p>
        )}
      </div>
    </div>
  );
}

/** Questions from one topic, or from a mix of topics whose names are kept back until the question is answered. */
export function PracticeSession({ topic, mix }: { topic: string; mix?: never } | { topic?: never; mix: string[] }) {
  const withToken = useWithToken();
  const [objectives, setObjectives] = useState<Record<string, Objective>>({});
  const [instance, setInstance] = useState<QuestionInstance | null>(null);
  const [values, setValues] = useState<Record<string, string>>({});
  const [hintsUsed, setHintsUsed] = useState<string[]>([]);
  const [result, setResult] = useState<AttemptResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [problems, setProblems] = useState<Record<string, string>>({});
  const [activeField, setActiveField] = useState<string | null>(null);
  const startedAt = useRef(0);
  const feedbackRef = useRef<HTMLHeadingElement>(null);

  // Take the student to the marking as soon as it arrives.
  useEffect(() => {
    if (result) feedbackRef.current?.focus();
  }, [result]);

  useEffect(() => {
    let cancelled = false;
    withToken(practiceApi.objectives)
      .then((o) => !cancelled && setObjectives(Object.fromEntries(o.map((x) => [x.id, x]))))
      .catch((e) => !cancelled && setError(describeApiError(e)));
    return () => {
      cancelled = true;
    };
  }, [withToken]);

  async function newQuestion() {
    setBusy(true);
    setError(null);
    try {
      const next = await withToken(practiceApi.createInstance, {
        topic,
        mix,
        // A different kind of question from the last one, when the topic has more than one.
        avoid_template_id: instance?.template_id,
      });
      setInstance(next);
      setValues({});
      setHintsUsed([]);
      setResult(null);
      setProblems({});
      setActiveField(null);
      startedAt.current = Date.now();
    } catch (e) {
      setError(describeApiError(e));
    } finally {
      setBusy(false);
    }
  }

  async function submit() {
    if (!instance) return;
    const { response, problems: found } = buildResponse(
      instance.response_fields,
      values,
    );
    setProblems(found);
    const firstProblem = instance.response_fields.find((f) => found[f.name]);
    if (firstProblem) {
      document.getElementById(fieldId(firstProblem.name))?.focus();
      return;
    }
    setBusy(true);
    setError(null);
    try {
      setResult(
        await withToken(practiceApi.submitAttempt, instance.id, {
          response,
          hints_used: hintsUsed,
          time_taken_ms: Date.now() - startedAt.current,
          mode: mix ? "mixed" : "topic",
        }),
      );
    } catch (e) {
      setError(describeApiError(e));
    } finally {
      setBusy(false);
    }
  }

  function tryAgain() {
    setResult(null);
    startedAt.current = Date.now();
  }

  function change(name: string, value: string) {
    setValues((prev) => ({ ...prev, [name]: value }));
    setProblems((prev) => (prev[name] ? { ...prev, [name]: "" } : prev));
  }

  const title = (code: string) => objectives[code]?.title ?? code;

  if (!instance) {
    return (
      <>
        {error && <ErrorNotice className="mb-4">{error}</ErrorNotice>}
        <Button onClick={newQuestion} disabled={busy}>
          {busy ? <Loader2 aria-hidden className="size-4 animate-spin" /> : <Shuffle aria-hidden className="size-4" />}
          Start a question
        </Button>
      </>
    );
  }

  const fields = instance.response_fields;
  const writable = fields.filter((f) => f.kind !== "choice");
  const active = writable.find((f) => f.name === activeField) ?? writable[0];
  const nextHint = instance.hints.find((h) => !hintsUsed.includes(h.id));
  const locked = busy || result !== null;

  return (
    <div className="space-y-8">
      {/* Quiet until the question is answered, so it never competes with "Check my answer". */}
      <Button variant={result ? "default" : "outline"} onClick={newQuestion} disabled={busy}>
        <Shuffle aria-hidden className="size-4" /> Next question
      </Button>

      <section aria-labelledby="question-heading">
        {/* In a mix the skills would give the method away, so there is nothing to label. */}
        {!mix && (
          <div className="mb-4 flex flex-wrap items-center gap-2">
            <Badge variant="muted">{instance.scenario.title}</Badge>
            {instance.objectives.map((o) => (
              <Badge key={o.id} variant={o.is_primary ? "default" : "muted"}>
                {title(o.id)}
              </Badge>
            ))}
          </div>
        )}
        <QuestionText>{instance.prompt}</QuestionText>
        {/* Keyed so that an open table does not stay open for the next question. */}
        <QuestionGraphs key={instance.id} graphs={instance.figures} />

        {!result && active && (
          <div className="sticky top-0 z-10 -mx-1 mt-4 hidden bg-paper px-1 py-2 pointer-coarse:block">
            <SymbolBar
              kind={active.kind}
              disabled={busy}
              getInput={() => document.getElementById(fieldId(active.name)) as HTMLInputElement | null}
              onInsert={(v) => change(active.name, v)}
            />
          </div>
        )}

        <div className="mt-8 grid gap-x-5 gap-y-5 sm:grid-cols-2 pointer-coarse:mt-4">
          {fields.map((field) => (
            <div
              key={field.name}
              className={cn(
                "min-w-0",
                field.kind !== "choice" && "row-span-2 grid grid-rows-subgrid",
                (field.kind === "choice" || isMaths(field)) && "sm:col-span-2",
              )}
            >
              {field.kind === "choice" ? (
                <ChoiceInput
                  field={field}
                  value={values[field.name] ?? ""}
                  locked={locked}
                  onChange={(v) => change(field.name, v)}
                />
              ) : (
                <TextInput
                  field={field}
                  value={values[field.name] ?? ""}
                  problem={problems[field.name]}
                  locked={locked}
                  onChange={(v) => change(field.name, v)}
                  onFocus={() => setActiveField(field.name)}
                />
              )}
            </div>
          ))}
        </div>

        <div aria-live="polite" className="mt-6 space-y-2 empty:hidden">
          {instance.hints
            .filter((h) => hintsUsed.includes(h.id))
            .map((h) => (
              <HintNote key={h.id}>
                <MathText>{h.text}</MathText>
              </HintNote>
            ))}
        </div>

        {!result && (
          <>
            {error && <ErrorNotice className="mt-6">{error}</ErrorNotice>}
            <div className="mt-6 flex flex-wrap gap-3">
              <Button onClick={submit} disabled={busy}>
                {busy && <Loader2 aria-hidden className="size-4 animate-spin" />}
                Check my answer
              </Button>
              {nextHint && (
                <Button variant="ghost" onClick={() => setHintsUsed((prev) => [...prev, nextHint.id])}>
                  <Lightbulb aria-hidden className="size-4" />
                  {hintsUsed.length ? "Show another hint" : "Show a hint"}
                </Button>
              )}
            </div>
          </>
        )}
      </section>

      {result && (
        <section aria-labelledby="feedback-heading" className="border-t border-rule pt-8">
          <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
            <SectionTitle id="feedback-heading" ref={feedbackRef} tabIndex={-1} className="scroll-mt-8 outline-none">
              Feedback
            </SectionTitle>
            <Badge variant={OUTCOME_BADGE[result.outcome]}>
              Attempt {result.attempt_number}: {result.outcome}
            </Badge>
          </div>
          <p className="mt-1 text-sm text-muted">
            Each step is marked separately and recorded as evidence for its objective. Only the
            structured answers above are marked, not free-form working.
          </p>

          <ul className="mt-5 divide-y divide-rule border-y border-rule">
            {result.steps.map((s) => (
              <li key={s.step} className="flex gap-3 py-3">
                <OutcomeIcon outcome={s.outcome} />
                <div className="min-w-0">
                  <p className="text-xs leading-5 text-muted">
                    {title(s.objective)}
                    {s.outcome !== "correct" && <span className={OUTCOME_TEXT[s.outcome]}> · {s.outcome}</span>}
                  </p>
                  <p className="mt-0.5 text-sm leading-6">
                    <MathText>{s.feedback}</MathText>
                  </p>
                </div>
              </li>
            ))}
          </ul>

          <SubsectionTitle className="mt-8">Worked solution</SubsectionTitle>
          <ol className="mt-3 space-y-5">
            {result.worked_solution.map((s, i) => (
              <li key={i} className="grid grid-cols-[1.5rem_minmax(0,1fr)] gap-x-2">
                <span aria-hidden className="font-heading text-lg leading-6 text-muted">{i + 1}.</span>
                <div>
                  <p className="text-sm font-medium leading-6">{s.title}</p>
                  <p className="mt-1 leading-7 text-ink/90">
                    <MathText>{s.text}</MathText>
                  </p>
                </div>
              </li>
            ))}
          </ol>

          {error && <ErrorNotice className="mt-6">{error}</ErrorNotice>}
          <div className="mt-8 flex flex-wrap gap-3">
            <Button variant="outline" onClick={tryAgain} disabled={busy}>
              <RefreshCw aria-hidden className="size-4" /> Try this question again
            </Button>
            <Button onClick={newQuestion} disabled={busy}>
              {busy ? <Loader2 aria-hidden className="size-4 animate-spin" /> : <Shuffle aria-hidden className="size-4" />}
              Another question
            </Button>
          </div>
        </section>
      )}
    </div>
  );
}
