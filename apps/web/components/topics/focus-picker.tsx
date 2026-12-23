"use client";

import { FOCUS_OPTIONS } from "@/components/topics/levels";
import type { LevelFocus } from "@/lib/api";
import { cn } from "@/lib/utils";

export function FocusPicker({ value, onChange }: { value: LevelFocus; onChange: (v: LevelFocus) => void }) {
  return (
    <fieldset className="flex flex-wrap items-center gap-3">
      <legend className="sr-only">Level to focus on</legend>
      <span aria-hidden className="text-sm text-muted">Show</span>
      {FOCUS_OPTIONS.map((o) => (
        <label
          key={o.value}
          className={cn(
            "cursor-pointer rounded-md border px-3 py-1.5 text-sm has-[:focus-visible]:outline-2",
            value === o.value ? "border-accent bg-accent-soft text-accent" : "border-rule-strong hover:border-ink",
          )}
        >
          <input
            type="radio"
            name="level-focus"
            className="sr-only"
            checked={value === o.value}
            onChange={() => onChange(o.value)}
          />
          {o.label}
        </label>
      ))}
    </fieldset>
  );
}
