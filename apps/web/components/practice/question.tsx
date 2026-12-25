import { Lightbulb } from "lucide-react";

import { MathText } from "@/components/maths/notation";
import { cn } from "@/lib/utils";

/** The question. Both kinds of practice use this, so it is always the largest text after the title. */
export function QuestionText({ children }: { children: string }) {
  return (
    <>
      <h2 id="question-heading" className="sr-only">
        Question
      </h2>
      <p data-testid="question-prompt" className="whitespace-pre-line font-heading text-xl leading-9">
        <MathText>{children}</MathText>
      </p>
    </>
  );
}

/** A hint always looks like this, so it is never mistaken for marking. */
export function HintNote({ className, children }: { className?: string; children: React.ReactNode }) {
  return (
    <div className={cn("flex gap-2.5 rounded-md bg-warn-soft px-4 py-3 text-sm leading-6", className)}>
      <Lightbulb aria-hidden className="mt-1 size-4 shrink-0 text-warn" />
      <div className="min-w-0 flex-1">{children}</div>
    </div>
  );
}
