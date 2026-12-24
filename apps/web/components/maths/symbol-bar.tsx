"use client";

import { flushSync } from "react-dom";

import type { FieldKind } from "@/lib/api";

type Key = { label: React.ReactNode; name: string; insert: string; caret?: number; numbers?: boolean };

const KEYS: Key[] = [
  { label: <>x²</>, name: "squared", insert: "^2" },
  { label: <>x<sup>n</sup></>, name: "to the power of", insert: "^" },
  { label: "( )", name: "brackets", insert: "()", caret: 1 },
  { label: "+", name: "plus", insert: "+" },
  { label: "−", name: "minus", insert: "-", numbers: true },
  { label: "×", name: "times", insert: "*" },
  { label: "÷", name: "divided by", insert: "/" },
  { label: "=", name: "equals", insert: "=" },
];

/**
 * Symbols that are slow to reach on a touch keyboard. They type into `input` at the caret.
 * Shown on touch screens only. Out of the tab order because every symbol can also be typed.
 */
export function SymbolBar({
  kind,
  disabled,
  getInput,
  onInsert,
}: {
  kind: FieldKind;
  disabled?: boolean;
  getInput: () => HTMLInputElement | null;
  onInsert: (value: string) => void;
}) {
  const numeric = kind === "number" || kind === "number_list";

  function press(key: Key) {
    const input = getInput();
    if (!input) return;
    const start = input.selectionStart ?? input.value.length;
    const end = input.selectionEnd ?? start;
    const caret = start + (key.caret ?? key.insert.length);
    const next = input.value.slice(0, start) + key.insert + input.value.slice(end);
    // Rendered at once, so the caret is already in place for the next keystroke.
    flushSync(() => onInsert(next));
    input.focus({ preventScroll: true });
    input.setSelectionRange(caret, caret);
  }

  return (
    <div role="group" aria-label="Insert a symbol" className="hidden gap-1 pointer-coarse:flex">
      {KEYS.map((key) => (
        <button
          key={key.name}
          type="button"
          tabIndex={-1}
          aria-label={key.name}
          disabled={disabled || (numeric && !key.numbers)}
          // Keeps the caret, and the phone keyboard, where they are.
          onMouseDown={(e) => e.preventDefault()}
          onClick={() => press(key)}
          className="h-11 min-w-0 flex-1 rounded-md border border-rule-strong bg-surface font-heading text-base leading-none text-ink transition-colors active:bg-accent-soft disabled:bg-paper disabled:text-muted disabled:opacity-60 sm:max-w-14"
        >
          {key.label}
        </button>
      ))}
    </div>
  );
}
