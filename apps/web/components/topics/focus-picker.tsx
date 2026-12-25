"use client";

import { FOCUS_OPTIONS } from "@/components/topics/levels";
import type { LevelFocus } from "@/lib/api";
import { cn } from "@/lib/utils";

export function FocusPicker({ value, onChange }: { value: LevelFocus; onChange: (v: LevelFocus) => void }) {
  return (
    <fieldset className="inline-flex gap-1 rounded-md border border-rule-strong bg-surface p-1">
      <legend className="sr-only">Level to focus on</legend>
      {FOCUS_OPTIONS.map((o) => (
        <label
          key={o.value}
          className={cn(
            "flex h-8 cursor-pointer items-center rounded px-4 text-sm transition-colors has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-offset-2 has-[:focus-visible]:outline-accent pointer-coarse:h-11",
            value === o.value ? "bg-accent font-medium text-white" : "text-muted hover:bg-accent-soft hover:text-ink active:bg-accent-soft active:text-ink",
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
