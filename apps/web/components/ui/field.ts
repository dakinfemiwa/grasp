/**
 * Shared by every text input and select. On touch screens the text is 16px, because iPadOS and iOS
 * zoom the page when a smaller field is focused, and the field is 44px tall.
 */
export const fieldClass =
  "h-10 w-full min-w-0 rounded-md border border-field bg-surface px-3 text-sm text-ink placeholder:text-muted hover:border-accent focus:border-accent focus:outline-2 focus:outline-offset-0 focus:outline-accent disabled:border-rule-strong disabled:bg-surface-locked disabled:text-muted aria-invalid:border-bad aria-invalid:outline-bad pointer-coarse:h-11 pointer-coarse:text-base";

/** Added to a field whose answer has been marked. */
export const lockedFieldClass = "border-rule-strong bg-surface-locked text-muted hover:border-rule-strong";
